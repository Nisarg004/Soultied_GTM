"""How couples respond to the machine. Every effect size comes from assumptions.yaml.

Each couple uses the same random draws in every run, so any difference comes from the machine alone.
A nudge multiplies the AVERAGE hazard of couples still waiting, including those who would never act.
That is what turns some "never" couples into joins, and it's the model's most important assumption.

Seat timings use the real settings (trigger times, holdout, quiet hours, the cap, daily approval).
Not modelled: the daily message cap, and approval delays for Week-1 and Keep messages.
"""
from __future__ import annotations

import math
import random
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from gtm.config import assumptions, settings
from gtm.policy import next_shared_start
from gtm.state import in_holdout
from sim.world import Couple, LogNormal, Member, join_delay, share_delay

JOIN, SHARE = join_delay(), share_delay()


class Machine(BaseModel):
    on: bool = True                  # the nudges, the week-1 plan and the Plus offers
    scale: float = 1.0               # multiplies every lift: 0.5 pessimistic, 1.5 optimistic
    instant_approval: bool = False   # False = approved once a day (v1); True = Tier B
    doorway: str = "A"               # the invite page the partner sees; A is today's, so it changes nothing


class Outcome(BaseModel):
    holdout: bool
    seated: bool
    whole: bool
    plus: bool
    nudges: int
    shared_at: datetime | None = None   # when the invite went out, in this run
    joined_at: datetime | None = None   # when the partner took the seat, in this run


def doorway_multiplier(machine: Machine) -> float:
    """How much the partner's invite page multiplies the join hazard in the first hours after the invite."""
    m = assumptions()["doorway"]["join_hazard_multiplier"][machine.doorway]
    return 1 + (m - 1) * machine.scale


class Window(BaseModel):
    """A nudge's effect, in hours since the delay began."""

    start: float
    end: float
    multiplier: float


def approval_time(due: datetime, instant: bool) -> datetime:
    if instant:
        return due
    cfg = settings()["approval"]
    zone = ZoneInfo(cfg["timezone"])
    local = due.astimezone(zone)
    session = datetime.combine(local.date(), time.fromisoformat(cfg["daily_session_ist"]), tzinfo=zone)
    if session < local:
        session += timedelta(days=1)
    return session.astimezone(due.tzinfo)


def _hours(a: datetime, b: datetime) -> float:
    return (b - a).total_seconds() / 3600


def _reach(member: Member, offers: bool = False) -> float:
    """1 for email, or the weaker in-app effect if this member hasn't agreed to email."""
    return 1.0 if (member.offers if offers else member.email) else assumptions()["response"]["in_app_multiplier"]


def extra_event_time(windows: list[Window], delay: LogNormal, ever: float, energy: float) -> float | None:
    """When the added hazard triggers an event that otherwise wouldn't have happened yet, or None.

    `ever` is the share of couples who would do it in the end. Overlapping nudges multiply.
    """
    edges = sorted({w.start for w in windows} | {w.end for w in windows})
    for a, b in zip(edges, edges[1:]):
        boost = math.prod(w.multiplier for w in windows if w.start <= a and b <= w.end) - 1
        hazard = boost * math.log((1 - ever * delay.cdf(a)) / (1 - ever * delay.cdf(b)))
        if hazard <= 0:
            continue
        if energy <= hazard:
            return a + (b - a) * energy / hazard
        energy -= hazard
    return None


def _delivery(couple: Couple, trigger: str, due: datetime, machine: Machine) -> tuple[datetime, float]:
    """When a nudge arrives, and how strongly it multiplies the hazard."""
    r = assumptions()["response"]
    approved = approval_time(due, machine.instant_approval)
    sent = next_shared_start(approved, [(couple.inviter.timezone, False)])
    assert sent is not None   # one person's window always opens within a day
    bonus = r["deferred_bonus"] if sent > approved else 1.0
    return sent, 1 + (r["lift"][trigger] - 1) * machine.scale * _reach(couple.inviter) * bonus


def _seat(couple: Couple, machine: Machine, rng: random.Random,
          nudges_on: bool = True) -> tuple[datetime | None, datetime | None, int]:
    """Return when the invite went out, when the partner joins, and how many Seat nudges were delivered.

    `nudges_on` is False for a place held out from nudges. The partner's invite page still applies to it,
    because the page is part of the product and not a message.
    """
    world, r, triggers = assumptions()["world"], assumptions()["response"], settings()["triggers"]
    share_energy, join_energy = rng.expovariate(1), rng.expovariate(1)
    u_join, u_delay = rng.random(), rng.random()
    shared, joined, nudges = couple.shared_at, couple.joined_at, 0
    rate = world["seat_rate_by_source"][couple.source]
    p_share = rate + (1 - rate) * (1 - world["never_shared_of_unseated"])
    seat_hours = settings()["state"]["second_seat_days"] * 24
    ever_join = min(1.0, rate / JOIN.cdf(seat_hours) / p_share)   # of couples who shared

    # S0 acts on sharing: a couple who never shared has no join hazard to multiply.
    due = couple.created_at + timedelta(hours=triggers["S0"]["after"])
    if nudges_on and (shared is None or shared > due):
        sent, multiplier = _delivery(couple, "S0", due, machine)
        if shared is None or sent < shared:
            nudges += 1
            start = _hours(couple.created_at, sent)
            window = Window(start=start, end=start + r["nudge_window_hours"], multiplier=multiplier)
            extra = extra_event_time([window], SHARE, p_share, share_energy)
            if extra is not None:
                new_share = couple.created_at + timedelta(hours=extra)
                if shared is None:
                    shared = new_share
                    if u_join < ever_join:
                        delay = JOIN.between(u_delay, 0, world["join_delay_max_hours"])
                        joined = shared + timedelta(hours=delay)
                elif new_share < shared:   # they'd have shared later anyway, so the join moves up too
                    joined = joined - (shared - new_share) if joined else None
                    shared = new_share
    if shared is None:
        return shared, joined, nudges

    windows: list[Window] = []
    door = doorway_multiplier(machine)
    if door > 1:   # a better invite page works from the moment the invite lands
        windows.append(Window(start=0, end=assumptions()["doorway"]["window_hours"], multiplier=door))
    order = (["S2", "S3"] if nudges else ["S1", "S2", "S3"]) if nudges_on else []
    for i, trigger in enumerate(order):
        due = shared + timedelta(hours=triggers[trigger]["after"])
        sent, multiplier = _delivery(couple, trigger, due, machine)
        if i + 1 < len(order):
            next_due = shared + timedelta(hours=triggers[order[i + 1]]["after"])
            if approval_time(due, machine.instant_approval) >= next_due:
                continue   # a newer nudge replaced this one before anyone approved it
        if nudges >= settings()["caps"]["seat_nudges_per_place"]:
            break
        start = _hours(shared, sent)
        so_far = extra_event_time(windows, JOIN, ever_join, join_energy)
        if (joined is not None and joined <= sent) or (so_far is not None and so_far <= start):
            break
        nudges += 1
        windows.append(Window(start=start, end=start + r["nudge_window_hours"], multiplier=multiplier))
    extra = extra_event_time(windows, JOIN, ever_join, join_energy)
    if extra is not None:
        new_join = shared + timedelta(hours=extra)
        joined = new_join if joined is None else min(joined, new_join)
    return shared, joined, nudges


def simulate(couple: Couple, machine: Machine) -> Outcome:
    world, r = assumptions()["world"], assumptions()["response"]
    rng = random.Random(f"response-{couple.place_id}")
    u_offer, u_active = rng.random(), rng.random()
    holdout = in_holdout(couple.place_id, settings()["holdout"]["percent"], {})
    before = couple.seated()
    nudged = machine.on and not holdout
    if nudged or doorway_multiplier(machine) > 1:
        shared, joined, nudges = _seat(couple, machine, rng, nudges_on=nudged)
    else:
        shared, joined, nudges = couple.shared_at, couple.joined_at, 0
    limit = timedelta(days=settings()["state"]["second_seat_days"])
    seated = joined is not None and joined - couple.created_at <= limit

    p_week2 = world["week2_both_back"]
    if seated and not before:
        p_week2 *= r["recovered_week2_multiplier"]
    if machine.on:   # the holdout only skips Seat nudges, so everyone seated gets the week-1 plan
        reach = (_reach(couple.inviter) + _reach(couple.partner)) / 2
        p_week2 += r["week1_plan_points"] * machine.scale * reach
    whole = seated and couple.u_week2 < p_week2

    plus = whole and couple.u_plus < world["plus_of_week2"]
    if machine.on and whole and not plus and couple.u_limit < world["limit_without_plus"]:
        # Size the extra sales so limit-hitting couples convert k1_multiplier times as often.
        p = world["plus_of_week2"]
        buyers, others = p * world["limit_before_plus"], (1 - p) * world["limit_without_plus"]
        reach = (_reach(couple.inviter, True) + _reach(couple.partner, True)) / 2
        boost = (r["k1_multiplier"] - 1) * machine.scale * reach
        plus = u_active < r["k1_active_share"] and u_offer < boost * buyers / others
    return Outcome(holdout=holdout, seated=seated, whole=whole, plus=plus, nudges=nudges,
                   shared_at=shared, joined_at=joined)
