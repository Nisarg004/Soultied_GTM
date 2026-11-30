"""Channel allocator: rank sources by whole couples per founder hour, allowing for small samples."""
from __future__ import annotations

import math
import random
from functools import lru_cache

from pydantic import BaseModel

from gtm.config import assumptions, settings


class Allocation(BaseModel):
    source: str
    seat_rate: float          # average of Beta(1 + seated, 1 + unseated)
    low: float                # 90% range
    high: float
    whole_per_hour: float
    minutes: int


@lru_cache(maxsize=256)
def _draws(source: str, seated: int, unseated: int, count: int) -> tuple[float, ...]:
    rng = random.Random(f"allocator-{source}-{seated}-{unseated}")
    return tuple(rng.betavariate(1 + seated, 1 + unseated) for _ in range(count))


def _split(total: int, weights: dict[str, float]) -> dict[str, int]:
    """Whole minutes that add up to exactly `total`."""
    exact = {k: total * w for k, w in weights.items()}
    minutes = {k: math.floor(v) for k, v in exact.items()}
    for k in sorted(exact, key=lambda k: minutes[k] - exact[k])[: total - sum(minutes.values())]:
        minutes[k] += 1
    return minutes


def allocate(stats: dict[str, tuple[int, int]], week2_rate: float | None) -> list[Allocation]:
    """`stats` maps each source to (couples seated, rooms built)."""
    cfg = assumptions()["allocator"]
    signups: dict[str, float] = cfg["signups_per_founder_hour"]
    factor = assumptions()["world"]["signup_to_place"] * (week2_rate or cfg["default_week2_rate"])
    draws = {}
    for source in signups:
        seated, built = stats.get(source, (0, 0))
        draws[source] = _draws(source, seated, built - seated, cfg["draws"])

    usable = [s for s in signups if s not in cfg["not_repeatable"]]
    wins = dict.fromkeys(usable, 0)
    for i in range(cfg["draws"]):   # how often is each source the best use of an hour?
        wins[max(usable, key=lambda s: signups[s] * draws[s][i])] += 1
    explore = cfg["exploration_share"]
    weights = {s: explore / len(usable) + (1 - explore) * wins[s] / cfg["draws"] for s in usable}
    minutes = _split(settings()["find"]["founder_minutes_per_week"], weights)

    rows = []
    for source in signups:
        seated, built = stats.get(source, (0, 0))
        rate = (1 + seated) / (2 + built)
        ordered = sorted(draws[source])
        rows.append(Allocation(
            source=source, seat_rate=rate, low=ordered[int(0.05 * len(ordered))],
            high=ordered[int(0.95 * len(ordered))], whole_per_hour=signups[source] * factor * rate,
            minutes=minutes.get(source, 0)))
    return sorted(rows, key=lambda r: -r.whole_per_hour)
