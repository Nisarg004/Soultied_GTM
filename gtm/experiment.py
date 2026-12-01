"""Read an A/B test of the partner's invite page, in plain words.

The measure is simple: of the invites that went out, how many partners took the seat within 72 hours.
Each page's rate gets a range (a Beta posterior, which behaves sensibly with small counts), and we ask
one question: how likely is it that the new page really beats today's? The answer is one of four calls.

    ship          the chance is high enough and every page has enough finished invites
    drop          the chance is low enough that the new page is probably not better
    keep testing  not enough evidence yet
    not enough    still too few finished invites to say anything

Only a page that has been shown to people can be read. Nothing here sends anything.
"""
from __future__ import annotations

import random
from typing import Literal

from pydantic import BaseModel

from gtm.config import settings

Call = Literal["ship", "drop", "keep_testing", "not_enough"]


class Counts(BaseModel):
    """Finished invites only: ones sent at least `metric_hours` ago."""

    n: int
    joined: int


class ArmReadout(BaseModel):
    variant: str
    n: int
    joined: int
    rate: float
    low: float
    high: float


class Readout(BaseModel):
    control: str
    arms: list[ArmReadout]
    best: str | None            # the new page with the best chance of beating the control
    p_beats_control: float | None
    lift_points: float | None   # best minus control, in percentage points (the middle estimate)
    lift_low: float | None
    lift_high: float | None
    p_harm: float | None        # chance the best new page is `harm_points` or more WORSE than today's
    harm_alert: bool            # true when that chance is high: roll the page back, whatever the call says
    call: Call
    reason: str


def _draws(counts: Counts, rng: random.Random, n: int) -> list[float]:
    return [rng.betavariate(1 + counts.joined, 1 + counts.n - counts.joined) for _ in range(n)]


def _band(sorted_values: list[float], mass: float) -> tuple[float, float]:
    tail = (1 - mass) / 2
    last = len(sorted_values) - 1
    return sorted_values[round(tail * last)], sorted_values[round((1 - tail) * last)]


def readout(counts: dict[str, Counts], seed: int = 0, draws: int | None = None) -> Readout:
    """Compare every page with the control. Deterministic for a given seed."""
    cfg = {**settings()["doorway"]["test"], **({"draws": draws} if draws else {})}
    control = cfg["control"]
    if control not in counts:
        raise ValueError(f"The control page {control!r} has no counts")
    rng = random.Random(f"readout-{seed}")
    draws = {v: _draws(c, rng, cfg["draws"]) for v, c in sorted(counts.items())}

    arms = []
    for variant, c in sorted(counts.items()):
        low, high = _band(sorted(draws[variant]), cfg["credible"])
        arms.append(ArmReadout(variant=variant, n=c.n, joined=c.joined, rate=c.joined / c.n if c.n else 0.0,
                               low=low, high=high))
    others = [v for v in counts if v != control]
    if not others:
        return Readout(control=control, arms=arms, best=None, p_beats_control=None, lift_points=None,
                       lift_low=None, lift_high=None, p_harm=None, harm_alert=False, call="not_enough",
                       reason="Only the control page has been shown.")

    # Several new pages means several comparisons, so the bar for "ship" rises with their number.
    bar = 1 - (1 - cfg["ship_probability"]) / len(others)
    p = {v: sum(a > b for a, b in zip(draws[v], draws[control])) / cfg["draws"] for v in others}
    best = max(others, key=lambda v: p[v])
    diff = sorted(100 * (a - b) for a, b in zip(draws[best], draws[control]))
    low, high = _band(diff, cfg["credible"])
    middle = diff[len(diff) // 2]
    worst = max(others, key=lambda v: sum(100 * (b - a) >= cfg["harm_points"] for a, b in zip(draws[v], draws[control])))
    p_harm = sum(100 * (b - a) >= cfg["harm_points"] for a, b in zip(draws[worst], draws[control])) / cfg["draws"]
    smallest = min(counts[v].n for v in [control, best])
    alert = p_harm >= cfg["harm_probability"] and smallest >= cfg["min_per_arm"] // 2

    if smallest < cfg["min_per_arm"]:
        call, reason = "not_enough", (
            f"Only {smallest} finished invites on the smaller page. Wait for {cfg['min_per_arm']} before deciding.")
    elif p[best] >= bar:
        call, reason = "ship", (
            f"Page {best} has a {p[best]:.0%} chance of beating today's page, which clears the {bar:.1%} bar.")
    elif p[best] <= cfg["stop_probability"]:
        call, reason = "drop", (
            f"Page {best} has only a {p[best]:.0%} chance of beating today's page. Keep today's.")
    else:
        call, reason = "keep_testing", (
            f"Page {best} has a {p[best]:.0%} chance of beating today's page. That is promising but not settled.")
    if alert:
        reason = (f"Roll back page {worst}. It is likely {cfg['harm_points']} points or more worse than today's "
                  f"({p_harm:.0%} chance). " + reason)
    return Readout(control=control, arms=arms, best=best, p_beats_control=p[best], lift_points=middle,
                   lift_low=low, lift_high=high, p_harm=p_harm, harm_alert=alert, call=call, reason=reason)
