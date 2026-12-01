"""Baseline vs machine on the same simulated couples. Writes out/impact.csv and charts."""
from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path
from statistics import NormalDist, fmean
from typing import Any

from pydantic import BaseModel

from gtm import config
from gtm.config import ROOT, assumptions, brand, settings
from sim.calibrate import compare, funnel
from sim.generate import generate
from sim.response_model import Machine, Outcome, simulate
from sim.world import Couple, build_world

WEEKS = 8
COLUMNS = ["Scenario", "Approval", "Seat rate", "Whole couples (8 weeks)", "Whole couples a week", "Plus couples",
           "Plus range (90% of runs, machine effect only)", "Seat lift, same couples on vs off (points)", "Weeks to prove (10% holdout)",
           "Weeks to prove (50% holdout)", "Cost per whole couple (Rs)", "Cost per extra whole couple (Rs)"]


class Result(BaseModel):
    """Averages over many simulated 8-week worlds."""

    seat_rate: float
    whole: float
    plus: float
    plus_low: int
    plus_high: int
    treated_rate: float
    holdout_rate: float


def weeks_to_prove(base: float, effect: float, holdout: float, places_per_week: float) -> float:
    """Weeks until a lift this size would usually be statistically clear."""
    if effect <= 0:
        return math.inf
    e = assumptions()["experiment"]
    z = NormalDist().inv_cdf((1 + e["confidence"]) / 2) + NormalDist().inv_cdf(e["power"])
    treated = base + effect
    spread = treated * (1 - treated) / (1 - holdout) + base * (1 - base) / holdout
    return spread * (z / effect) ** 2 / places_per_week


def summarise(worlds: list[list[Couple]], machine: Machine) -> Result:
    runs: list[list[Outcome]] = [[simulate(c, machine) for c in world] for world in worlds]
    everyone = [o for run_ in runs for o in run_]
    plus = sorted(sum(o.plus for o in run_) for run_ in runs)

    def rate(group: list[Outcome]) -> float:
        return fmean(o.seated for o in group)

    return Result(
        seat_rate=rate(everyone), whole=fmean(sum(o.whole for o in run_) for run_ in runs), plus=fmean(plus),
        plus_low=plus[int(0.05 * len(plus))], plus_high=plus[min(len(plus) - 1, int(0.95 * len(plus)))],
        treated_rate=rate([o for o in everyone if not o.holdout]),
        holdout_rate=rate([o for o in everyone if o.holdout]),
    )


def machine_cost() -> float:
    """Tools plus founder time for the whole experiment, in rupees."""
    c = assumptions()["costs"]
    return WEEKS * (c["tools_rupees_per_month"] / c["weeks_per_month"]
                    + c["founder_hours_per_week"] * c["founder_rupees_per_hour"])


def _row(name: str, approval: str, r: Result, base: Result, places_per_week: float,
         messages: bool = True) -> dict[str, Any]:
    """`messages` is False for a change to the invite page alone: it sends nothing, so there is no holdout
    to prove it against and no founder time to cost. The A/B readout (gtm/experiment.py) is how it is proven."""
    on = r is not base
    # Draws are stratified to pin the baseline to the appendix, so a baseline range would be falsely exact.
    # The same couples in both runs, so this isn't blurred by which couples landed in the holdout.
    lift = (r.treated_rate - base.treated_rate) if on else 0.0
    extra = r.whole - base.whole

    def weeks(holdout: float) -> str:
        value = weeks_to_prove(base.seat_rate, lift, holdout, places_per_week)
        return f"{math.ceil(value)}" if on and math.isfinite(value) else "-"

    values = [
        name, approval, f"{r.seat_rate:.1%}", f"{r.whole:.0f}", f"{r.whole / WEEKS:.1f}", f"{r.plus:.1f}",
        f"{r.plus_low}-{r.plus_high}" if on else "-", f"{100 * lift:+.1f}" if on else "-",
        weeks(0.10) if messages else "-", weeks(0.50) if messages else "-",
        f"{machine_cost() / r.whole:.0f}" if on and messages else "-",
        f"{machine_cost() / extra:.0f}" if on and messages and extra > 0 else "-",
    ]
    return dict(zip(COLUMNS, values, strict=True))


def run(seed: int, replications: int, out: Path, charts: bool = True) -> list[dict[str, Any]]:
    gate = compare(funnel(generate(seed, WEEKS)))
    if not all(row.ok for row in gate):
        sys.exit("Stopped: the baseline is more than 3 points away from the case appendix. Run sim.calibrate.")
    worlds = [build_world(seed + i, WEEKS) for i in range(replications)]
    places = len(worlds[0]) / WEEKS
    base = summarise(worlds, Machine(on=False))
    rows = [_row("Baseline (machine off)", "-", base, base, places)]
    results = {"Baseline": base}
    for name, scale in assumptions()["response"]["scenarios"].items():
        results[name.capitalize()] = summarise(worlds, Machine(scale=scale))
        rows.append(_row(name.capitalize(), "Once a day, 21:00 IST (v1)", results[name.capitalize()], base, places))
    results["Automatic"] = summarise(worlds, Machine(instant_approval=True))
    rows.append(_row("Expected, with Tier B", "Pre-approved templates, sent on time", results["Automatic"], base, places))
    results["Partner page"] = summarise(worlds, Machine(on=False, doorway="C"))
    rows.append(_row("Partner page C only", "No messages; only the invite page changes", results["Partner page"],
                     base, places, messages=False))
    results["Nudges and page"] = summarise(worlds, Machine(doorway="C"))
    rows.append(_row("Expected, plus partner page C", "Once a day, 21:00 IST (v1), and the new page",
                     results["Nudges and page"], base, places))

    out.mkdir(parents=True, exist_ok=True)
    with (out / "impact.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    if charts:
        draw_charts(results, out / "charts")
    return rows


def draw_charts(results: dict[str, Result], folder: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import font_manager

    font_path = str(ROOT / brand()["font"])
    font_manager.fontManager.addfont(font_path)
    matplotlib.rcParams["text.parse_math"] = False
    matplotlib.rcParams["font.family"] = font_manager.FontProperties(fname=font_path).get_name()
    folder.mkdir(parents=True, exist_ok=True)
    scenarios = ["Baseline", "Pessimistic", "Expected", "Optimistic"]
    _bars("Whole couples in 8 weeks", scenarios, [results[s].whole for s in scenarios], "{:.0f}",
          folder / "whole_couples.png")
    _bars("Plus couples in 8 weeks", scenarios, [results[s].plus for s in scenarios], "{:.1f}",
          folder / "plus_couples.png")
    speeds = {"Machine off": "Baseline", "Approved once a day": "Expected", "Sent on time (Tier B)": "Automatic"}
    _bars("Couples with both seats taken", list(speeds), [100 * results[k].seat_rate for k in speeds.values()],
          "{:.1f}%", folder / "approval_speed.png")


def _bars(title: str, labels: list[str], values: list[float], fmt: str, path: Path) -> None:
    """Horizontal bars labelled directly. The baseline is always Starlight and the machine Terracotta."""
    from matplotlib import pyplot as plt

    p = brand()["palette"]
    fig, ax = plt.subplots(figsize=(8, 0.75 * len(labels) + 1.6), dpi=160, facecolor=p["paper_light"])
    ax.set_facecolor(p["paper_light"])
    colours = [p["starlight"], *[p["terracotta"]] * (len(labels) - 1)]
    positions = list(range(len(labels)))[::-1]
    ax.barh(positions, values, color=colours, height=0.55)
    for y, value in zip(positions, values):
        ax.text(value + max(values) * 0.015, y, fmt.format(value), va="center", color=p["ink"], fontsize=15)
    ax.set_yticks(positions, labels, color=p["ink"], fontsize=13)
    ax.set_xticks([])
    ax.set_xlim(0, max(values) * 1.15)
    ax.tick_params(length=0)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(p["ink"])
    ax.set_title(title, loc="left", color=p["ink"], fontsize=18, pad=14)
    fig.text(0.99, 0.02, "Simulated couples, stated assumptions", ha="right", color=p["cocoa"], fontsize=9)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(path, facecolor=p["paper_light"])
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--replications", type=int, default=assumptions()["response"]["replications"])
    args = parser.parse_args()
    rows = run(args.seed, args.replications, config.OUT)
    print(f"SIMULATED impact: average of {args.replications} seeded 8-week worlds, same couples in every scenario.\n")
    for row in rows:
        print(row["Scenario"] + (f"  [{row['Approval']}]" if row["Approval"] != "-" else ""))
        for column in COLUMNS[2:]:
            if row[column] != "-":
                print(f"    {column:<46}{row[column]:>8}")
    holdout = settings()["holdout"]["percent"]
    print(f"\nThe holdout is {holdout}%. Wrote out/impact.csv and out/charts/. Effect sizes: config/assumptions.yaml.")


if __name__ == "__main__":
    main()
