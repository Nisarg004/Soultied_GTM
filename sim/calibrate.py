"""Check the synthetic baseline against the case appendix (page 13). Exits 1 if any stage is off."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from gtm.config import ROOT, assumptions, settings
from sim.generate import demo_couples

APPENDIX = {"signups": 1968, "places": 1464, "seated": 624, "week2": 274, "plus": 20}   # case page 13


class Funnel(BaseModel):
    signups: int
    places: int
    never_shared: int
    seated: int
    week2: int
    plus: int
    by_source: dict[str, float]


class Row(BaseModel):
    stage: str
    generated: float
    appendix: float
    ok: bool


def funnel(events: list[dict[str, Any]]) -> Funnel:
    demo = {c["place_id"] for c in demo_couples()["couples"]}
    demo_users = {e["user_id"] for c in demo_couples()["couples"] for e in c["events"]}
    created: dict[str, dict[str, Any]] = {}
    joined: dict[str, datetime] = {}
    shared, plus, signups = set(), set(), set()
    letters: dict[str, list[datetime]] = {}
    for e in events:
        if e["user_id"] in demo_users or e.get("place_id") in demo:
            continue
        place, at = e.get("place_id"), datetime.fromisoformat(e["at"])
        match e["event"]:
            case "signed_up": signups.add(e["user_id"])
            case "place_created": created[place] = e
            case "invite_shared": shared.add(place)
            case "partner_joined": joined[place] = at
            case "letter_opened": letters.setdefault(place, []).append(at)
            case "plus_started": plus.add(place)
    st = settings()["state"]
    seat_window = timedelta(days=st["second_seat_days"])
    seated = {p for p, at in joined.items() if at - datetime.fromisoformat(created[p]["at"]) <= seat_window}
    low, high = timedelta(days=st["week1_days"]), timedelta(days=st["week2_end_day"])
    week2 = {p for p in seated if any(low <= at - joined[p] < high for at in letters.get(p, []))}
    built = Counter(e["source"] for e in created.values())
    won = Counter(created[p]["source"] for p in seated)
    return Funnel(
        signups=len(signups), places=len(created), never_shared=len(set(created) - shared - set(joined)),
        seated=len(seated), week2=len(week2), plus=len(plus & week2),
        by_source={s: won[s] / built[s] for s in built},
    )


def compare(f: Funnel) -> list[Row]:
    a, limit = APPENDIX, assumptions()["world"]["max_calibration_gap_points"]
    pairs = [
        ("Sign-up -> place built", f.places / f.signups, a["places"] / a["signups"]),
        ("Place -> second seat (7 days)", f.seated / f.places, a["seated"] / a["places"]),
        ("Second seat -> both back, week 2", f.week2 / f.seated, a["week2"] / a["seated"]),
        ("Week 2 -> Plus in 30 days", f.plus / f.week2, a["plus"] / a["week2"]),
    ]
    return [Row(stage=s, generated=g, appendix=x, ok=abs(g - x) * 100 <= limit) for s, g, x in pairs]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=Path, default=ROOT / "data" / "events.jsonl")
    args = parser.parse_args()
    events = [json.loads(line) for line in args.events.read_text(encoding="utf-8").splitlines()]
    f = funnel(events)
    rows = compare(f)
    print("SYNTHETIC baseline vs the case appendix (page 13)\n")
    print(f"{'Stage':<36}{'Generated':>10}{'Appendix':>10}{'Gap':>8}")
    for r in rows:
        gap = (r.generated - r.appendix) * 100
        print(f"{r.stage:<36}{r.generated:>10.1%}{r.appendix:>10.1%}{gap:>+7.1f}  {'ok' if r.ok else 'OFF'}")
    print("\nCounts: " + "  ".join(f"{k} {getattr(f, k):,} (appendix {v:,})" for k, v in APPENDIX.items()))
    print("\nSecond-seat rate by source (information only: small samples)")
    for source, target in assumptions()["world"]["seat_rate_by_source"].items():
        print(f"  {source:<16}{f.by_source[source]:>7.1%}  appendix {target:.0%}")
    sys.exit(0 if all(r.ok for r in rows) else 1)


if __name__ == "__main__":
    main()
