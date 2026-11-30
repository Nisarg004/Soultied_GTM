"""Dashboard numbers. Everything is per couple (place), never per user."""
from __future__ import annotations

import json
import math
import sqlite3
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from statistics import NormalDist

from pydantic import BaseModel

from gtm.config import settings
from gtm.review import founder_minutes
from gtm.schema import from_iso
from gtm.state import PlaceState, load_states


class Arm(BaseModel):
    n: int = 0
    seated: int = 0

    @property
    def rate(self) -> float | None:
        return self.seated / self.n if self.n else None


class Lift(BaseModel):
    points: float
    low: float
    high: float


class WeekRow(BaseModel):
    week: date
    built: int
    seated: int
    whole: int       # both seats filled, and both back in week 2
    complete: bool   # every couple from this week has had time to finish week 2


class Dashboard(BaseModel):
    funnel: dict[str, int]
    weeks: list[WeekRow]
    treated: Arm
    holdout: Arm
    lift: Lift | None
    by_source: dict[str, Arm]
    week2_rate: float | None
    plus_per_100_week2: float | None
    guard_first_try: float | None
    fallbacks: int
    withdrawals: int
    llm_cost_inr: float
    founder_minutes: dict[str, float]
    messages: dict[str, int]


def compare_arms(treated: Arm, holdout: Arm) -> Lift | None:
    """Treated minus holdout in points, with a 95% interval. None when either group is too small."""
    minimum = settings()["dashboard"]["min_sample"]
    if treated.rate is None or holdout.rate is None or min(treated.n, holdout.n) < minimum:
        return None
    p, q = treated.rate, holdout.rate
    half = NormalDist().inv_cdf(0.975) * math.sqrt(p * (1 - p) / treated.n + q * (1 - q) / holdout.n)
    return Lift(points=100 * (p - q), low=100 * (p - q - half), high=100 * (p - q + half))


def machine_started_at(conn: sqlite3.Connection) -> datetime | None:
    row = conn.execute("SELECT value FROM kv WHERE key = 'machine_started_at'").fetchone()
    return from_iso(row["value"]) if row else None


def whole(state: PlaceState) -> bool:
    return state.seated_in_window() and state.week2


def _weeks(states: list[PlaceState], now: datetime) -> list[WeekRow]:
    groups: dict[date, list[PlaceState]] = defaultdict(list)
    for s in states:
        if s.created_at:
            day = s.created_at.date()
            groups[day - timedelta(days=day.weekday())].append(s)
    cfg = settings()["state"]
    wait = timedelta(days=7 + cfg["second_seat_days"] + cfg["week2_end_day"])
    return [
        WeekRow(week=week, built=len(group), seated=sum(s.seated_in_window() for s in group),
                whole=sum(whole(s) for s in group), complete=now.date() >= week + wait)
        for week, group in sorted(groups.items())
    ]


def dashboard(conn: sqlite3.Connection, now: datetime) -> Dashboard:
    states = [s for s in load_states(conn).values() if s.created_at]
    seated = [s for s in states if s.seated_in_window()]
    back = [s for s in seated if s.week2]
    plus = [s for s in back if s.plus_started_at]
    funnel = {
        "built": len(states),
        "never_shared": sum(s.shared_at is None and not s.is_seated() for s in states),
        "shared_not_joined": sum(s.shared_at is not None and not s.is_seated() for s in states),
        "seated": len(seated), "week2": len(back), "plus": len(plus),
    }
    start, hours = machine_started_at(conn), settings()["dashboard"]["seat_window_hours"]
    arms = {True: Arm(), False: Arm()}
    for s in states:
        assert s.created_at is not None
        if now - s.created_at >= timedelta(hours=hours) and (start is None or s.created_at >= start):
            arms[s.holdout].n += 1
            arms[s.holdout].seated += s.seated_within(hours)

    by_source: dict[str, Arm] = defaultdict(Arm)
    for s in states:
        arm = by_source[s.source or "unknown"]
        arm.n, arm.seated = arm.n + 1, arm.seated + s.seated_in_window()

    # Couples can only be counted in the week-2 rate once their week 2 is over.
    end = timedelta(days=settings()["state"]["week2_end_day"])
    finished = [s for s in seated if s.joined_at and now - s.joined_at >= end]
    month = timedelta(days=settings()["state"]["plus_window_days"])
    full_month = [s for s in back if s.joined_at and now - s.joined_at >= month]
    bought = [s for s in full_month if s.joined_at and s.plus_started_at and s.plus_started_at - s.joined_at <= month]
    drafts = [json.loads(r["provenance"]) for r in conn.execute("SELECT provenance FROM variants")]
    written = [p for p in drafts if p["attempts"]]
    clean = sum(1 for p in written if p["regenerations"] == 0 and not p["fallback"])
    cost = conn.execute("SELECT COALESCE(SUM(cost_usd), 0) AS c FROM llm_usage").fetchone()["c"]
    status = Counter(r["status"] for r in conn.execute("SELECT status FROM messages"))
    return Dashboard(
        funnel=funnel, weeks=_weeks(states, now), treated=arms[False], holdout=arms[True],
        lift=compare_arms(arms[False], arms[True]), by_source=dict(by_source),
        week2_rate=sum(s.week2 for s in finished) / len(finished) if finished else None,
        plus_per_100_week2=100 * len(bought) / len(full_month) if full_month else None,
        guard_first_try=clean / len(written) if written else None,
        fallbacks=sum(p["fallback"] for p in drafts),
        withdrawals=conn.execute(
            "SELECT COUNT(DISTINCT user_id) AS n FROM consent_ledger WHERE source = 'user' AND granted = 0"
        ).fetchone()["n"],
        llm_cost_inr=cost * settings()["llm"]["usd_to_inr"], founder_minutes=founder_minutes(conn),
        messages=dict(status),
    )
