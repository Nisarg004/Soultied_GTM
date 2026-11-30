"""The hidden synthetic world: who each couple is and what they would do with no machine.

Outcome draws are stratified (evenly spread, then shuffled), so one seeded run stays close to the
case appendix without changing any rate.
"""
from __future__ import annotations

import math
import random
from datetime import datetime, timedelta
from statistics import NormalDist
from typing import Any
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from gtm.config import assumptions, settings

NORMAL = NormalDist()


class LogNormal(BaseModel):
    """Delay in hours."""

    mu: float
    sigma: float

    def cdf(self, hours: float) -> float:
        return 0.0 if hours <= 0 else NORMAL.cdf((math.log(hours) - self.mu) / self.sigma)

    def between(self, u: float, low: float, high: float) -> float:
        """Inverse-CDF draw, truncated to (low, high)."""
        p = self.cdf(low) + u * (self.cdf(high) - self.cdf(low))
        return math.exp(self.mu + self.sigma * NORMAL.inv_cdf(min(max(p, 1e-9), 1 - 1e-9)))


def join_delay() -> LogNormal:
    w = assumptions()["world"]
    median = w["join_delay_median_hours"]
    sigma = math.log(settings()["dashboard"]["seat_window_hours"] / median) / NORMAL.inv_cdf(w["join_within_72h"])
    return LogNormal(mu=math.log(median), sigma=sigma)


def share_delay() -> LogNormal:
    w = assumptions()["world"]
    return LogNormal(mu=math.log(w["share_delay_median_hours"]), sigma=w["share_delay_sigma"])


class Member(BaseModel):
    user_id: str
    country: str
    timezone: str
    email: bool
    push: bool
    offers: bool


class Couple(BaseModel):
    place_id: str
    week: int
    source: str
    channel: str
    inviter: Member
    partner: Member
    created_at: datetime
    shared_at: datetime | None
    joined_at: datetime | None
    u_week2: float
    u_plus: float
    u_limit: float

    def seated(self) -> bool:
        limit = timedelta(days=settings()["state"]["second_seat_days"])
        return self.joined_at is not None and self.joined_at - self.created_at <= limit


def stratified(rng: random.Random, n: int) -> list[float]:
    draws = [(i + rng.random()) / n for i in range(n)]
    rng.shuffle(draws)
    return draws


def pick(u: float, weights: dict[str, float]) -> str:
    total, acc = sum(weights.values()), 0.0
    for key, weight in weights.items():
        acc += weight / total
        if u < acc:
            return key
    return key


def local_moment(rng: random.Random, day: datetime, tz: str) -> datetime:
    """A time on `day` in zone `tz`, weighted by the daily activity curve."""
    hour = rng.choices(range(24), weights=assumptions()["world"]["hourly_activity"])[0]
    local = day.astimezone(ZoneInfo(tz)).replace(hour=hour, minute=rng.randrange(60), second=rng.randrange(60))
    return local.astimezone(day.tzinfo)


def _member(rng: random.Random, user_id: str, country: str) -> Member:
    w = assumptions()["world"]
    email = rng.random() < w["consent_email"]
    return Member(
        user_id=user_id, country=country, timezone=assumptions()["country_timezones"][country],
        email=email, push=rng.random() < w["consent_push"],
        offers=email and rng.random() < w["consent_offers_given_email"],
    )


def _wake_shift(rng: random.Random, joined: datetime, tz: str, not_after: datetime) -> datetime:
    """Move joins drawn while the partner sleeps to their morning, without crossing `not_after`."""
    weights = assumptions()["world"]["hourly_activity"]
    local = joined.astimezone(ZoneInfo(tz))
    if rng.random() < weights[local.hour] / max(weights) or local.hour >= 8:
        return joined
    shifted = joined + timedelta(hours=8 - local.hour)
    return shifted if shifted < not_after else joined


def build_world(seed: int, weeks: int) -> list[Couple]:
    rng = random.Random(seed)
    cfg = assumptions()["world"]
    start = datetime.fromisoformat(cfg["start"])
    per_week: list[int] = cfg["places_per_week"][:weeks]
    n = sum(per_week)
    week_of = [w for w, count in enumerate(per_week) for _ in range(count)]
    sources = [pick(u, cfg["source_mix"]) for u in stratified(rng, n)]

    seat_u = [0.0] * n
    for source in cfg["source_mix"]:
        rows = [i for i in range(n) if sources[i] == source]
        for i, u in zip(rows, stratified(rng, len(rows))):
            seat_u[i] = u

    seat_hours = settings()["state"]["second_seat_days"] * 24
    joins, shares = join_delay(), share_delay()
    late_factor = 1 / joins.cdf(seat_hours) - 1   # later joiners, per couple seated inside 7 days
    couples: list[Couple] = []
    for i in range(n):
        country = pick(rng.random(), cfg["country_mix"])
        away = country
        if rng.random() < cfg["cross_timezone_share"]:
            away = pick(rng.random(), {c: p for c, p in cfg["country_mix"].items() if c != country})
        inviter = _member(rng, f"usr_{seed}_{i:05d}a", country)
        partner = _member(rng, f"usr_{seed}_{i:05d}b", away)
        day = start + timedelta(days=7 * week_of[i] + rng.randrange(7), hours=12)
        created = local_moment(rng, day, inviter.timezone)

        rate = cfg["seat_rate_by_source"][sources[i]]
        seated = seat_u[i] < rate
        shared = seated or rng.random() >= cfg["never_shared_of_unseated"]
        shared_at = joined_at = None
        if shared:
            share_hours = shares.between(rng.random(), 0, cfg["share_delay_max_hours"])
            shared_at = created + timedelta(hours=share_hours)
            deadline = created + timedelta(hours=seat_hours)
            p_late = rate * late_factor / ((1 - rate) * (1 - cfg["never_shared_of_unseated"]))
            if seated:
                hours = joins.between(rng.random(), 0, seat_hours - share_hours)
                joined_at = _wake_shift(rng, shared_at + timedelta(hours=hours), partner.timezone, deadline)
            elif rng.random() < p_late:
                hours = joins.between(rng.random(), seat_hours, cfg["join_delay_max_hours"])
                joined_at = shared_at + timedelta(hours=hours)
        couples.append(Couple(
            place_id=f"plc_{seed}_{i:05d}", week=week_of[i], source=sources[i],
            channel=pick(rng.random(), cfg["channel_mix"]), inviter=inviter, partner=partner,
            created_at=created, shared_at=shared_at, joined_at=joined_at,
            u_week2=0.0, u_plus=0.0, u_limit=rng.random(),
        ))

    _stratify(rng, couples, "u_week2", lambda c: c.seated())
    _stratify(rng, couples, "u_plus", lambda c: c.seated() and c.u_week2 < cfg["week2_both_back"])
    return couples


def _stratify(rng: random.Random, couples: list[Couple], field: str, in_group: Any) -> None:
    for group in (True, False):
        rows = [c for c in couples if in_group(c) is group]
        for couple, u in zip(rows, stratified(rng, len(rows))):
            setattr(couple, field, u)
