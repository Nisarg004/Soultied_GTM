"""Couple state: a pure fold over one place's events, plus the storage around it."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from collections import Counter
from collections.abc import Iterable
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from gtm.config import assumptions, settings
from gtm.consent import is_closed, is_erased, sync_from_event
from gtm.links import safe_soultied_url
from gtm.schema import Consent, Event, EventName, SideState, Stage, iso, parse_event


class Anomaly(BaseModel):
    code: str
    at: datetime


class Moment(BaseModel):
    """Something that happened, with the one detail we keep (a limit name or a service)."""

    at: datetime
    user_id: str
    detail: str = ""


class Nudge(BaseModel):
    """A message the machine really sent. Comes from `messages`, never from events."""

    trigger: str
    occurrence: str
    at: datetime


class PlaceState(BaseModel):
    place_id: str
    stage: Stage = Stage.BUILT
    inviter_id: str | None = None
    partner_id: str | None = None
    inviter_tz: str | None = None
    partner_tz: str | None = None
    inviter_tz_inferred: bool = False
    partner_tz_inferred: bool = False
    inviter_country: str | None = None
    partner_country: str | None = None
    source: str | None = None
    channel: str | None = None
    invite_url: str | None = None
    consent_by_user: dict[str, Consent] = {}
    created_at: datetime | None = None
    shared_at: datetime | None = None
    joined_at: datetime | None = None
    activity: dict[str, list[datetime]] = {}
    letters: list[datetime] = []
    movie_nights: list[Moment] = []
    limits_hit: list[Moment] = []
    week2: bool = False
    plus_started_at: datetime | None = None
    plus_until: datetime | None = None
    plus_payer_id: str | None = None
    quiet_at: datetime | None = None
    holdout: bool = False
    anomalies: list[Anomaly] = []
    nudges_sent: list[Nudge] = []   # joined on when loading; never stored in place_state

    @property
    def last_active_by_user(self) -> dict[str, datetime]:
        return {user: times[-1] for user, times in self.activity.items() if times}

    def anomaly_codes(self) -> set[str]:
        return {a.code for a in self.anomalies}

    def is_seated(self) -> bool:
        return self.partner_id is not None

    def seated_within(self, hours: float) -> bool:
        if self.joined_at is None or self.created_at is None:
            return False
        return self.joined_at - self.created_at <= timedelta(hours=hours)

    def seated_in_window(self) -> bool:
        return self.seated_within(settings()["state"]["second_seat_days"] * 24)

    def is_plus(self, now: datetime) -> bool:
        if self.plus_started_at is None or self.plus_started_at > now:
            return False
        return self.plus_until is None or now < self.plus_until

    def members(self) -> list[str]:
        """Only people who have actually joined Soultied."""
        return [u for u in (self.inviter_id, self.partner_id) if u]

    def role_of(self, user_id: str) -> str | None:
        return {self.inviter_id: "inviter", self.partner_id: "partner"}.get(user_id)

    def zone_of(self, user_id: str) -> tuple[str, bool]:
        tz, inferred = (
            (self.inviter_tz, self.inviter_tz_inferred) if user_id == self.inviter_id
            else (self.partner_tz, self.partner_tz_inferred)
        )
        return tz or assumptions()["fallback_timezone"], inferred or tz is None

    def country_of(self, user_id: str) -> str | None:
        return self.inviter_country if user_id == self.inviter_id else self.partner_country

    def active_days(self, user_id: str, now: datetime, days: int) -> int:
        zone = ZoneInfo(self.zone_of(user_id)[0])
        since = now - timedelta(days=days)
        return len({t.astimezone(zone).date() for t in self.activity.get(user_id, []) if since < t <= now})

    def fire_days(self, now: datetime) -> int:
        """The streak of days both showed up, still alive if it reached today or yesterday."""
        zone = ZoneInfo(self.inviter_tz or assumptions()["fallback_timezone"])
        dates = {t.astimezone(zone).date() for t in self.letters if t <= now}
        day = now.astimezone(zone).date()
        if day not in dates:
            day -= timedelta(days=1)
        streak = 0
        while day in dates:
            streak, day = streak + 1, day - timedelta(days=1)
        return streak

    def comparable(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude={"anomalies", "nudges_sent"})

    def lossy(self) -> bool:
        """True when missing event fields left a gap no refold can fill."""
        return (
            self.inviter_tz_inferred or self.partner_tz_inferred
            or "join_without_share" in self.anomaly_codes()
        )


def in_holdout(place_id: str, percent: int, overrides: dict[str, bool]) -> bool:
    if place_id in overrides:
        return overrides[place_id]
    return int(hashlib.sha256(place_id.encode()).hexdigest(), 16) % 100 < percent


def _zone_and_country(events: list[Event], user_id: str) -> tuple[str, bool, str | None]:
    mine = [e for e in events if e.user_id == user_id]
    country = next((e.country for e in reversed(mine) if e.country), None)
    known = next((e.timezone for e in reversed(mine) if e.timezone), None)
    if known:
        return known, False, country
    a = assumptions()
    return a["country_timezones"].get(country, a["fallback_timezone"]), True, country


def _plus_end(event: Event) -> datetime | None:
    """When Plus ends, or None if it renews by itself or we can't tell."""
    raw = event.meta.get("expires_at")
    if isinstance(raw, str):
        try:
            end = datetime.fromisoformat(raw)
        except ValueError:
            end = None
        if end is not None and end.tzinfo is not None:
            return end.astimezone(timezone.utc)
    if event.country == "IN":   # Indian codes never renew by themselves (case page 4)
        days = settings()["state"]["plan_days"].get(event.meta.get("plan"))
        return event.at + timedelta(days=days) if days else None
    return None


def fold(events: Iterable[Event]) -> PlaceState:
    """All of one place's events -> its state. Arrival order doesn't matter."""
    ordered = sorted(events, key=lambda e: (e.at, e.key()))
    if not ordered:
        raise ValueError("fold needs at least one event")
    named: dict[str, list[Event]] = {}
    for e in ordered:
        named.setdefault(e.event, []).append(e)
    cfg = settings()
    place_id = ordered[0].place_id or ""
    state = PlaceState(
        place_id=place_id,
        holdout=in_holdout(place_id, cfg["holdout"]["percent"], cfg["holdout"]["overrides"]),
    )

    def note(code: str, at: datetime) -> None:
        state.anomalies.append(Anomaly(code=code, at=at))

    created = named.get(EventName.PLACE_CREATED, [])
    shares = named.get(EventName.INVITE_SHARED, [])
    origin = created[0] if created else (shares[0] if shares else None)
    if origin:
        state.inviter_id, state.source, state.channel = origin.user_id, origin.source, origin.channel
    if created:
        state.created_at = created[0].at
    else:
        note("missing_place_created", ordered[0].at)
    if shares:
        state.shared_at = shares[0].at
        state.channel = shares[0].channel or state.channel
        state.stage = Stage.SHARED

    state.invite_url = next(
        (url for e in reversed(created + shares) if (url := safe_soultied_url(e.meta.get("invite_url")))), None)

    for join in named.get(EventName.PARTNER_JOINED, []):
        if join.user_id == state.inviter_id:
            note("inviter_joined_own_place", join.at)
        elif state.partner_id is None:
            state.partner_id, state.joined_at = join.user_id, join.at
        elif join.user_id != state.partner_id:
            note("extra_join", join.at)
    if state.joined_at:
        state.stage = Stage.SEATED
        if state.shared_at is None or state.shared_at > state.joined_at:
            note("join_without_share", state.joined_at)

    if state.inviter_id:
        state.inviter_tz, state.inviter_tz_inferred, state.inviter_country = _zone_and_country(ordered, state.inviter_id)
    if state.partner_id:
        state.partner_tz, state.partner_tz_inferred, state.partner_country = _zone_and_country(ordered, state.partner_id)

    members = state.members()
    activity: dict[str, list[datetime]] = {u: [] for u in members}
    for e in ordered:
        if e.user_id in members:
            state.consent_by_user[e.user_id] = e.consent
        if e.event == EventName.WENT_QUIET:
            state.quiet_at = e.at
            continue
        together = e.event == EventName.LETTER_OPENED and state.joined_at is not None
        for user in members if together else [e.user_id]:
            if user in activity:
                activity[user].append(e.at)
    state.activity = activity

    if state.joined_at:
        state.letters = [e.at for e in named.get(EventName.LETTER_OPENED, [])]
    state.movie_nights = [
        Moment(at=e.at, user_id=e.user_id, detail=str(e.meta.get("service", "")))
        for e in named.get(EventName.MOVIE_NIGHT, [])
    ]
    state.limits_hit = [
        Moment(at=e.at, user_id=e.user_id, detail=str(e.meta.get("limit", "")))
        for e in named.get(EventName.LIMIT_REACHED, [])
    ]

    if state.joined_at:
        week1 = state.joined_at + timedelta(days=cfg["state"]["week1_days"])
        week2_end = state.joined_at + timedelta(days=cfg["state"]["week2_end_day"])
        state.week2 = any(week1 <= t < week2_end for t in state.letters)
        if any(state.joined_at <= t < week1 for t in state.letters):
            state.stage = Stage.ACTIVE_WEEK1
        if state.week2:
            state.stage = Stage.WEEK2

    purchases = named.get(EventName.PLUS_STARTED, [])
    if purchases:
        state.plus_started_at, state.plus_payer_id = purchases[0].at, purchases[-1].user_id
        ends = [_plus_end(p) for p in purchases]
        known_ends = [end for end in ends if end is not None]
        state.plus_until = max(known_ends) if len(known_ends) == len(ends) else None
        if state.is_seated():
            state.stage = Stage.PLUS
    return state


def side_state(state: PlaceState, now: datetime) -> SideState:
    if not state.is_seated() or state.joined_at is None:
        return SideState.NONE
    last = max([state.joined_at, *state.last_active_by_user.values()])
    if state.quiet_at and last <= state.quiet_at <= now:
        return SideState.QUIET
    silent_for = now - max([state.joined_at, *state.letters])
    if silent_for >= timedelta(days=settings()["state"]["churn_risk_silent_days"]):
        return SideState.CHURN_RISK
    return SideState.NONE


# --- storage -------------------------------------------------------------------------------------

class IngestResult(BaseModel):
    accepted: int = 0
    duplicates: int = 0
    rejected: dict[str, int] = {}


def ingest(conn: sqlite3.Connection, raws: list[Any], now: datetime) -> IngestResult:
    """Store new events and refold every place they touch, in one transaction."""
    result, rejected, touched = IngestResult(), Counter[str](), set[str]()
    with conn:
        for raw in raws:
            event, reason = parse_event(raw)
            if event is not None and is_erased(conn, event.user_id):
                event, reason = None, "user_erased"
            elif event is not None and is_closed(conn, event.place_id):
                event, reason = None, "place_closed"
            if event is None:
                rejected[reason or "invalid_event"] += 1
                conn.execute("INSERT INTO rejected_events (received_at, reason) VALUES (?, ?)", (iso(now), reason))
                continue
            added = conn.execute(
                "INSERT OR IGNORE INTO raw_events (key, place_id, user_id, at, event, body) VALUES (?, ?, ?, ?, ?, ?)",
                (event.key(), event.place_id, event.user_id, iso(event.at), event.event, event.canonical()),
            ).rowcount
            if not added:
                result.duplicates += 1
                continue
            result.accepted += 1
            sync_from_event(conn, event)
            if event.place_id:
                touched.add(event.place_id)
        for place_id in touched:
            recompute(conn, place_id)
    result.rejected = dict(rejected)
    return result


def recompute(conn: sqlite3.Connection, place_id: str) -> None:
    rows = conn.execute("SELECT body FROM raw_events WHERE place_id = ?", (place_id,)).fetchall()
    conn.execute("DELETE FROM anomalies WHERE place_id = ?", (place_id,))
    if not rows:
        conn.execute("DELETE FROM place_state WHERE place_id = ?", (place_id,))
        return
    state = fold(Event.model_validate_json(r["body"]) for r in rows)
    conn.executemany(
        "INSERT OR IGNORE INTO anomalies (place_id, code, at) VALUES (?, ?, ?)",
        [(place_id, a.code, iso(a.at)) for a in state.anomalies],
    )
    conn.execute(
        "INSERT INTO place_state (place_id, stage, created_at, body) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(place_id) DO UPDATE SET stage=excluded.stage, created_at=excluded.created_at, body=excluded.body",
        (place_id, state.stage, iso(state.created_at) if state.created_at else None,
         json.dumps(state.model_dump(mode="json", exclude={"nudges_sent"}))),
    )


def load_states(conn: sqlite3.Connection, place_ids: Iterable[str] | None = None) -> dict[str, PlaceState]:
    """States with the machine's own sent messages joined on."""
    if place_ids is None:
        rows = conn.execute("SELECT body FROM place_state").fetchall()
        sent = conn.execute(
            "SELECT DISTINCT place_id, trigger, occurrence, sent_at FROM messages WHERE status = 'sent' ORDER BY sent_at"
        ).fetchall()
    else:
        rows, sent = [], []
        for pid in place_ids:
            rows += conn.execute("SELECT body FROM place_state WHERE place_id = ?", (pid,)).fetchall()
            sent += conn.execute(
                "SELECT DISTINCT place_id, trigger, occurrence, sent_at FROM messages "
                "WHERE status = 'sent' AND place_id = ? ORDER BY sent_at", (pid,),
            ).fetchall()
    states = {s.place_id: s for s in (PlaceState.model_validate_json(r["body"]) for r in rows)}
    for row in sent:
        if row["place_id"] in states:
            states[row["place_id"]].nudges_sent.append(
                Nudge(trigger=row["trigger"], occurrence=row["occurrence"], at=row["sent_at"])
            )
    return states


def load_state(conn: sqlite3.Connection, place_id: str) -> PlaceState | None:
    return load_states(conn, [place_id]).get(place_id)
