"""Triggers: pure functions `(state, now) -> list[Intent]`. They only say that a moment exists."""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from gtm.config import assumptions, settings
from gtm.schema import SideState, iso
from gtm.state import PlaceState, side_state

SEAT = ("S0", "S1", "S2", "S3")
WEEK1 = ("W1", "W2", "W3", "W4", "W5")
KEEP = ("K1", "K2", "K3", "K4")
PRIORITY = ("K2", "K1", *SEAT, *WEEK1, "K3", "K4")   # when several fire at once, the first gets today's slot
ONCE = "once"


class Intent(BaseModel):
    trigger: str
    place_id: str
    occurrence: str     # one draft per (place, trigger, occurrence), ever
    user_ids: list[str]
    why: str            # shown to the founder; contains no names


def _cfg(trigger: str) -> dict[str, Any]:
    return settings()["triggers"][trigger]


def _sent(state: PlaceState, trigger: str) -> list[datetime]:
    return [n.at for n in state.nudges_sent if n.trigger == trigger]


def _sent_within(state: PlaceState, trigger: str, now: datetime, days: int) -> bool:
    return any(now - at < timedelta(days=days) for at in _sent(state, trigger))


def _age_between(start: datetime | None, now: datetime, low: float, high: float) -> bool:
    return start is not None and timedelta(hours=low) <= now - start < timedelta(hours=high)


def _hours(start: datetime, now: datetime) -> int:
    return int((now - start).total_seconds() // 3600)


# --- is the moment still true, ignoring timing? Also used to re-check a draft before it is sent ---

def _unshared(state: PlaceState, now: datetime) -> bool:
    return state.shared_at is None and not state.is_seated()


def _unjoined(state: PlaceState, now: datetime) -> bool:
    return state.shared_at is not None and not state.is_seated()


def _movie_nights_together(state: PlaceState) -> list[datetime]:
    joined = state.joined_at
    return [m.at for m in state.movie_nights if joined is not None and m.at >= joined]


def _week1_needed(trigger: str) -> Callable[[PlaceState, datetime], bool]:
    def needed(state: PlaceState, now: datetime) -> bool:
        if not state.is_seated():
            return False
        match trigger:
            case "W1":
                return not state.letters
            case "W2":   # no game event exists; hitting a games limit proves they have played
                return not any(m.detail in {"games", "escape_rooms"} for m in state.limits_hit)
            case "W3":
                return not _movie_nights_together(state)
            case "W4":
                return state.fire_days(now) < _cfg("W4")["fire_goal"]
            case _:
                return bool(state.letters or _movie_nights_together(state))
    return needed


def _quiet(state: PlaceState, now: datetime) -> bool:
    return side_state(state, now) == SideState.QUIET


CONDITIONS: dict[str, Callable[[PlaceState, datetime], bool]] = {
    "S0": _unshared, "S1": _unjoined, "S2": _unjoined, "S3": _unjoined,
    **{t: _week1_needed(t) for t in WEEK1},
    "K1": lambda s, now: s.is_seated(),
    "K2": lambda s, now: s.plus_until is not None and now < s.plus_until,
    "K3": _quiet,
    "K4": lambda s, now: s.is_seated() and not _quiet(s, now),
}


def still_relevant(trigger: str, occurrence: str, state: PlaceState, now: datetime) -> bool:
    if trigger == "K2" and state.plus_until and occurrence != iso(state.plus_until):
        return False   # they renewed, so this reminder is about an old end date
    return CONDITIONS[trigger](state, now)


# --- triggers ------------------------------------------------------------------------------------

def seat_triggers(state: PlaceState, now: datetime) -> list[Intent]:
    if state.is_seated() or state.inviter_id is None:
        return []
    found = []
    for trigger in SEAT:
        cfg = _cfg(trigger)
        start = state.created_at if trigger == "S0" else state.shared_at
        if not CONDITIONS[trigger](state, now) or not _age_between(start, now, cfg["after"], cfg["until"]):
            continue
        if _sent(state, trigger) or (trigger == "S1" and _sent(state, "S0")):
            continue
        assert start is not None
        what = "place built, invite never shared" if trigger == "S0" else "invite shared, partner has not joined"
        found.append(Intent(trigger=trigger, place_id=state.place_id, occurrence=ONCE,
                            user_ids=[state.inviter_id], why=f"{what}, {_hours(start, now)}h ago"))
    return found


def week1_triggers(state: PlaceState, now: datetime) -> list[Intent]:
    if not state.is_seated() or state.joined_at is None:
        return []
    found = []
    for trigger in WEEK1:
        cfg = _cfg(trigger)
        due = _age_between(state.joined_at, now, 24 * cfg["day"], 24 * cfg["until_day"])
        if due and not _sent(state, trigger) and CONDITIONS[trigger](state, now):
            found.append(Intent(trigger=trigger, place_id=state.place_id, occurrence=ONCE,
                                user_ids=state.members(), why=f"day {cfg['day']} together, step not done yet"))
    return found


def plus_offer(state: PlaceState, now: datetime) -> list[Intent]:
    """K1. Doesn't check for Plus: policy suppresses it, so the audit shows the decision."""
    cfg = _cfg("K1")
    recent = [m for m in state.limits_hit if _age_between(m.at, now, 0, cfg["fresh_hours"])]
    if not recent or not state.is_seated() or _sent_within(state, "K1", now, cfg["offer_gap_days"]):
        return []
    active = [state.active_days(u, now, cfg["lookback_days"]) for u in state.members()]
    if min(active) < cfg["active_days_needed"]:
        return []
    limit = recent[-1]
    return [Intent(trigger="K1", place_id=state.place_id, occurrence=iso(limit.at), user_ids=state.members(),
                   why=f"hit the {limit.detail or 'free'} limit; both active {min(active)}+ of the last "
                       f"{cfg['lookback_days']} days")]


def renewal(state: PlaceState, now: datetime) -> list[Intent]:
    """K2. Only plans with a known end date; plans that renew by themselves have none."""
    if state.plus_until is None or state.plus_payer_id is None or not state.is_seated():
        return []
    left = state.plus_until - now
    if not timedelta(0) < left <= timedelta(days=_cfg("K2")["before_expiry_days"]):
        return []
    return [Intent(trigger="K2", place_id=state.place_id, occurrence=iso(state.plus_until),
                   user_ids=[state.plus_payer_id], why=f"Plus ends in {left.days} days and won't renew by itself")]


def win_back(state: PlaceState, now: datetime) -> list[Intent]:
    cfg = _cfg("K3")
    if not _quiet(state, now) or state.quiet_at is None:
        return []
    if not _age_between(state.quiet_at, now, 0, 24 * cfg["fresh_days"]) or _sent_within(state, "K3", now, cfg["gap_days"]):
        return []
    return [Intent(trigger="K3", place_id=state.place_id, occurrence=iso(state.quiet_at),
                   user_ids=state.members(), why="neither partner has visited for 7 days")]


def referral(state: PlaceState, now: datetime) -> list[Intent]:
    cfg = _cfg("K4")
    if not CONDITIONS["K4"](state, now) or _sent_within(state, "K4", now, cfg["gap_days"]):
        return []
    fire = state.fire_days(now)
    if fire >= cfg["fire_goal"] and _age_between(max(state.letters), now, 0, cfg["fresh_hours"]):
        zone = ZoneInfo(state.inviter_tz or assumptions()["fallback_timezone"])
        last_day = max(t.astimezone(zone).date() for t in state.letters if t <= now)
        began = last_day - timedelta(days=fire - 1)
        return [Intent(trigger="K4", place_id=state.place_id, occurrence=f"fire:{began}",
                       user_ids=state.members(), why=f"the fire reached {fire} days")]
    window = timedelta(days=cfg["movie_window_days"])
    nights = [t for t in _movie_nights_together(state) if now - window < t <= now]
    if len(nights) >= cfg["movie_nights"] and _age_between(nights[-1], now, 0, cfg["fresh_hours"]):
        third = nights[cfg["movie_nights"] - 1]
        return [Intent(trigger="K4", place_id=state.place_id, occurrence=f"movies:{third.date()}",
                       user_ids=state.members(), why=f"{len(nights)} movie nights in {cfg['movie_window_days']} days")]
    return []


TRIGGERS: tuple[Callable[[PlaceState, datetime], list[Intent]], ...] = (
    seat_triggers, week1_triggers, plus_offer, renewal, win_back, referral,
)


def find_intents(state: PlaceState, now: datetime) -> list[Intent]:
    found = [intent for trigger in TRIGGERS for intent in trigger(state, now)]
    return sorted(found, key=lambda i: PRIORITY.index(i.trigger))
