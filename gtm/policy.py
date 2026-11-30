"""Policy: pure rules that decide whether, to whom, when and on which channel. Never what to say."""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from gtm.config import settings
from gtm.schema import iso
from gtm.state import PlaceState
from gtm.triggers import SEAT, Intent

Zone = tuple[str, bool]   # (IANA name, was it guessed from the country?)
MAX_DAYS_AHEAD = 7


class PolicyContext(BaseModel):
    """Everything the rules need beyond the couple's state, read before the decision."""

    consented: Callable[[str, str, str], bool]     # (user_id, channel, purpose)
    sent_at: dict[str, list[datetime]]             # past sends per user


class Decision(BaseModel):
    user_id: str
    role: str
    action: Literal["send", "hold_out", "reject"]
    reason_code: str
    channel: str | None = None
    send_at: datetime | None = None
    deferred: bool = False
    trail: list[str] = []


def _window(inferred: bool) -> tuple[time, time]:
    quiet = settings()["quiet_hours"]
    prefix = "inferred" if inferred else "window"
    return time.fromisoformat(quiet[f"{prefix}_open"]), time.fromisoformat(quiet[f"{prefix}_close"])


def is_open(at: datetime, zone: Zone) -> bool:
    opens, closes = _window(zone[1])
    return opens <= at.astimezone(ZoneInfo(zone[0])).time() < closes


def _openings(now: datetime, zone: Zone) -> list[datetime]:
    """When this person's window opens today, tomorrow and the day after (their time)."""
    tz, (opens, _) = ZoneInfo(zone[0]), _window(zone[1])
    today = now.astimezone(tz).date()
    return [
        datetime.combine(today + timedelta(days=d), opens, tzinfo=tz).astimezone(now.tzinfo) for d in range(3)
    ]


def next_shared_start(now: datetime, zones: list[Zone]) -> datetime | None:
    """The first moment from `now` when every window is open, or None if there isn't one in time.

    A shared window can only begin now, or when someone's window opens.
    """
    latest = now + timedelta(hours=settings()["quiet_hours"]["max_overlap_wait_hours"])
    candidates = sorted({now, *(t for zone in zones for t in _openings(now, zone))})
    return next((t for t in candidates if now <= t <= latest and all(is_open(t, z) for z in zones)), None)


def _channel(user_id: str, purpose: str, ctx: PolicyContext) -> tuple[str, str]:
    cfg = settings()["channels"]
    for channel in cfg["order"]:
        if channel == "push" and not cfg["push_enabled"]:
            continue
        if ctx.consented(user_id, channel, purpose):
            return channel, "ok"
    return "in_app", "no_consent_in_app"


def _schedule(users: list[str], state: PlaceState, ctx: PolicyContext, now: datetime) -> tuple[datetime | None, str]:
    """The first time that fits everyone's quiet hours AND daily cap."""
    zones = {u: state.zone_of(u) for u in users}
    cap = settings()["caps"]["per_user_per_local_day"]
    earliest, reason = now, "ok"
    for _ in range(MAX_DAYS_AHEAD):
        start = next_shared_start(earliest, list(zones.values()))
        if start is None:
            return None, "no_overlap"
        if reason == "ok" and start > now:
            reason = "quiet_hours_deferred"
        full: list[datetime] = []
        for user, (name, _) in zones.items():
            tz = ZoneInfo(name)
            day = start.astimezone(tz).date()
            if sum(t.astimezone(tz).date() == day for t in ctx.sent_at.get(user, [])) >= cap:
                full.append(datetime.combine(day + timedelta(days=1), time.min, tzinfo=tz))
        if not full:
            return start, reason
        earliest, reason = max(full).astimezone(now.tzinfo), "daily_cap_deferred"
    return None, "no_slot"


def decide(intent: Intent, state: PlaceState, ctx: PolicyContext, now: datetime) -> list[Decision]:
    """Apply the six rules in order. One decision per recipient, each with a reason code."""
    cfg = settings()
    is_seat = intent.trigger in SEAT

    # Rule 1: only contact people who have joined, and only the inviter for Seat nudges.
    rejected, users = [], []
    for user in intent.user_ids:
        role = state.role_of(user)
        if role is None:
            rejected.append(Decision(user_id=user, role="unknown", action="reject", reason_code="recipient_not_a_user"))
        elif is_seat and role != "inviter":
            rejected.append(Decision(user_id=user, role=role, action="reject", reason_code="seat_nudge_inviter_only"))
        else:
            users.append(user)
    if not users:
        return rejected

    def everyone(action: Literal["hold_out", "reject"], reason: str) -> list[Decision]:
        return rejected + [
            Decision(user_id=u, role=state.role_of(u) or "unknown", action=action, reason_code=reason,
                     channel=channels[u][0], trail=trail[u] + [reason])
            for u in users
        ]

    # Rule 2: consent per person, channel and purpose. Without it, an in-app card.
    purpose = cfg["consent"]["trigger_purpose"][intent.trigger]
    channels = {u: _channel(u, purpose, ctx) for u in users}
    trail = {u: [] if channels[u][1] == "ok" else [channels[u][1]] for u in users}

    # Rules 3 and 4: quiet hours in every recipient's time zone, plus the frequency caps.
    if is_seat and sum(n.trigger in SEAT for n in state.nudges_sent) >= cfg["caps"]["seat_nudges_per_place"]:
        return everyone("reject", "seat_cap_reached")
    start, reason = _schedule(users, state, ctx, now)
    times = {u: (start, reason) for u in users}
    if start is None and reason == "no_overlap":
        times = {u: (_schedule([u], state, ctx, now)[0], "no_overlap_split") for u in users}
    if any(t is None for t, _ in times.values()):
        return everyone("reject", "no_slot")

    # Rule 5: the holdout group is logged and never messaged.
    if state.holdout and intent.trigger in cfg["holdout"]["applies_to"]:
        return everyone("hold_out", "held_out")

    # Rule 6: suppression.
    if intent.trigger == "K1" and state.is_plus(now):
        return everyone("reject", "suppressed_already_plus")
    if is_seat and state.is_seated():
        return everyone("reject", "suppressed_already_seated")

    decisions = []
    for u in users:
        send_at, why = times[u]
        assert send_at is not None
        steps = trail[u] + ([why] if why != "ok" else [])
        decisions.append(Decision(
            user_id=u, role=state.role_of(u) or "unknown", action="send", channel=channels[u][0],
            send_at=send_at, deferred=send_at > now, reason_code=steps[-1] if steps else "ok",
            trail=steps + [f"send_at {iso(send_at)}"],
        ))
    return rejected + decisions
