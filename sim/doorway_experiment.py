"""How fast would an A/B test of the partner's invite page give the founder an answer?

Runs the real readout (gtm/experiment.py) week by week on simulated invites, in several worlds:
the page helps a lot, a bit, or not at all. Writes out/doorway.json for the dashboard and the brief.

    python -m sim.doorway_experiment
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timedelta
from statistics import median
from typing import Any

from gtm import config
from gtm.config import assumptions, settings
from gtm.experiment import Counts, Readout, readout
from sim.response_model import Machine, Outcome, simulate
from sim.world import Couple, build_world

WEEKS = 8
SCENARIOS = {"none": 0.0, "pessimistic": 0.5, "expected": 1.0, "optimistic": 1.5}   # scale on the doorway effect
SWEEP_DRAWS = 4000   # fewer random draws per weekly read, because there are hundreds of reads


def arm_of(place_id: str, arms: list[str]) -> str:
    """A fixed, even split by place. The same place always sees the same page."""
    return arms[int(hashlib.sha256(place_id.encode()).hexdigest(), 16) % len(arms)]


def _simulate(world: list[Couple], arms: list[str], scale: float) -> list[tuple[Couple, str, Outcome]]:
    return [(c, a, simulate(c, Machine(on=False, scale=scale, doorway=a)))
            for c in world for a in [arm_of(c.place_id, arms)]]

def counts_at(rows: list[tuple[Couple, str, Outcome]], cutoff: datetime) -> dict[str, Counts]:
    """Finished invites per page by `cutoff`: the invite went out and its 72 hours are over."""
    hours = timedelta(hours=settings()["doorway"]["test"]["metric_hours"])
    tally: dict[str, list[int]] = {}
    for _, arm, out in rows:
        n_joined = tally.setdefault(arm, [0, 0])
        if out.shared_at is None or out.shared_at + hours > cutoff:
            continue
        n_joined[0] += 1
        n_joined[1] += out.joined_at is not None and out.joined_at - out.shared_at <= hours
    return {arm: Counts(n=n, joined=j) for arm, (n, j) in tally.items()}


def sweep(rows: list[tuple[Couple, str, Outcome]], seed: int) -> list[tuple[int, dict[str, Counts], Readout]]:
    start = datetime.fromisoformat(assumptions()["world"]["start"])
    out = []
    for week in range(1, WEEKS + 1):
        counts = counts_at(rows, start + timedelta(weeks=week))
        out.append((week, counts, readout(counts, seed=seed * 100 + week, draws=SWEEP_DRAWS)))
    return out


def decision_week(reads: list[tuple[int, dict[str, Counts], Readout]]) -> tuple[int | None, str]:
    for week, _, r in reads:
        if r.call in ("ship", "drop"):
            return week, r.call
    return None, reads[-1][2].call


def run_scenario(worlds: list[list[Couple]], arms: list[str], scale: float, seed: int) -> dict[str, Any]:
    weeks, calls, rates = [], {"ship": 0, "drop": 0, "keep_testing": 0, "not_enough": 0}, {a: [] for a in arms}
    for i, world in enumerate(worlds):
        rows = _simulate(world, arms, scale)
        reads = sweep(rows, seed + i)
        week, call = decision_week(reads)
        calls[call] += 1
        if week is not None:
            weeks.append(week)
        final = reads[-1][1]
        for arm in arms:
            rates[arm].append(final[arm].joined / max(1, final[arm].n))
    n = len(worlds)
    return {
        "scale": scale,
        "true_rate": {a: round(sum(v) / n, 4) for a, v in rates.items()},
        "decided_by_week_8": round(len(weeks) / n, 3),
        "median_decision_week": median(weeks) if weeks else None,
        "calls": {k: round(v / n, 3) for k, v in calls.items()},
        "decided_by_week": [round(sum(w <= k for w in weeks) / n, 3) for k in range(1, WEEKS + 1)],
    }


def example_run(seed: int, scale: float, arms: list[str]) -> list[dict[str, Any]]:
    rows = _simulate(build_world(seed, WEEKS), arms, scale)
    out = []
    for week, counts, r in sweep(rows, seed):
        out.append({"week": week, "counts": {a: c.model_dump() for a, c in counts.items()},
                    "best": r.best, "p": r.p_beats_control, "lift": r.lift_points, "low": r.lift_low, "high": r.lift_high,
                    "p_harm": r.p_harm, "harm_alert": r.harm_alert, "call": r.call, "reason": r.reason})
    return out


def run(seed: int, replications: int) -> dict[str, Any]:
    cfg = settings()["doorway"]["test"]
    worlds = [build_world(seed + i, WEEKS) for i in range(replications)]
    result: dict[str, Any] = {
        "weeks": WEEKS, "replications": replications, "arms": cfg["arms"], "control": cfg["control"],
        "multipliers": assumptions()["doorway"]["join_hazard_multiplier"],
        "invites_per_week": round(sum(c.shared_at is not None for c in worlds[0]) / WEEKS, 1),
        "scenarios": {name: run_scenario(worlds, cfg["arms"], scale, seed) for name, scale in SCENARIOS.items()},
        "three_way_expected": run_scenario(worlds, ["A", "B", "C"], 1.0, seed),
        "example": example_run(seed, 1.0, cfg["arms"]),
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--replications", type=int, default=30)
    args = parser.parse_args()
    result = run(args.seed, args.replications)
    config.OUT.mkdir(parents=True, exist_ok=True)
    (config.OUT / "doorway.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(f"SIMULATED: {args.replications} seeded 8-week worlds, about {result['invites_per_week']} invites a week.")
    print(f"Test: {' vs '.join(result['arms'])}, even split. A read each week; stop on 'ship' or 'drop'.\n")
    for name, s in {**result["scenarios"], "three-way (expected)": result["three_way_expected"]}.items():
        print(f"{name:<22} true 72h join rate {s['true_rate']}  decided by wk8 {s['decided_by_week_8']:.0%}  "
              f"median wk {s['median_decision_week']}  calls {s['calls']}")
    print("\nWrote out/doorway.json")


if __name__ == "__main__":
    main()
