"""Turn the synthetic world into events in the case's format."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from gtm.config import ROOT, assumptions, settings
from sim.world import Couple, Member, build_world, local_moment

RawEvent = dict[str, Any]
DEMO_FILE = ROOT / "sim" / "demo_couples.json"


def demo_couples() -> dict[str, Any]:
    return json.loads(DEMO_FILE.read_text(encoding="utf-8"))


def _event(name: str, at: datetime, couple: Couple, who: Member, meta: RawEvent | None = None) -> RawEvent:
    body: RawEvent = {
        "event": name, "at": at.replace(microsecond=0).isoformat(), "place_id": couple.place_id,
        "user_id": who.user_id, "country": who.country, "timezone": who.timezone,
        "source": couple.source, "channel": couple.channel,
        "consent": {"email": who.email, "push": who.push},
        "meta": dict(meta or {}),
    }
    if who.offers:
        body["meta"]["consent_purposes"] = ["couple_updates", "offers"]
    return body


def _letters(rng: random.Random, couple: Couple, first_day: int, last_day: int, mean: float) -> list[RawEvent]:
    """At least one shared letter, on distinct days counted from the join."""
    assert couple.joined_at is not None
    days = list(range(first_day, last_day))
    count = min(len(days), max(1, round(rng.gauss(mean, 1))))
    out = []
    for day in sorted(rng.sample(days, count)):
        start = couple.joined_at + timedelta(days=day)
        at = local_moment(rng, start, couple.inviter.timezone)
        at = min(max(at, start), start + timedelta(hours=23))   # keep it inside this day since the join
        out.append(_event("letter_opened", at, couple, rng.choice([couple.inviter, couple.partner])))
    return out


def couple_events(rng: random.Random, couple: Couple) -> list[RawEvent]:
    cfg, state = assumptions()["world"], settings()["state"]
    inviter, partner = couple.inviter, couple.partner
    signup = _event("signed_up", couple.created_at - timedelta(minutes=rng.randint(2, 45)), couple, inviter)
    del signup["place_id"]
    events = [signup, _event("place_created", couple.created_at, couple, inviter)]
    if couple.shared_at:
        events.append(_event("invite_shared", couple.shared_at, couple, inviter))
    if not couple.joined_at:
        return events
    joined = couple.joined_at
    events.append(_event("partner_joined", joined, couple, partner))
    events += _letters(rng, couple, 0, state["week1_days"], cfg["letter_days_week1_mean"])
    if rng.random() < cfg["movie_night_prob"]:
        night = joined + timedelta(days=rng.randint(1, 5), hours=rng.randint(0, 12))
        services = ["netflix", "prime video", "jiohotstar", "youtube"]
        events.append(_event("movie_night", night, couple, inviter, {"service": rng.choice(services)}))

    # Late joiners never count as seated, so they are left out of the week-2 funnel too.
    if couple.seated() and couple.u_week2 < cfg["week2_both_back"]:
        events += _letters(rng, couple, state["week1_days"], state["week2_end_day"], cfg["letter_days_week2_mean"])
        events += _letters(rng, couple, state["week2_end_day"], 28, 2 * cfg["letter_days_week2_mean"])
        events += _money_events(rng, couple)
        return events
    last = max(datetime.fromisoformat(e["at"]) for e in events)
    events.append(_event("went_quiet", last + timedelta(days=7), couple, inviter))
    return events


def _money_events(rng: random.Random, couple: Couple) -> list[RawEvent]:
    cfg = assumptions()["world"]
    assert couple.joined_at is not None
    at = couple.joined_at + timedelta(days=rng.randint(15, 27), hours=rng.randint(0, 12))
    limit = {"limit": rng.choice(["movie_nights", "escape_rooms", "games"])}
    payer = rng.choice([couple.inviter, couple.partner])
    if couple.u_plus >= cfg["plus_of_week2"]:
        hit = couple.u_limit < cfg["limit_without_plus"]
        return [_event("limit_reached", at, couple, payer, limit)] if hit else []
    out = []
    if couple.u_limit < cfg["limit_before_plus"]:
        out.append(_event("limit_reached", at - timedelta(hours=rng.randint(1, 6)), couple, payer, limit))
    plan = "yearly" if rng.random() < cfg["yearly_plan_share"] else "monthly"
    meta: RawEvent = {"plan": plan}
    if payer.country == "IN":   # India buys a code that does not renew (case page 4)
        expires = at + timedelta(days=settings()["state"]["plan_days"][plan])
        meta["expires_at"] = expires.replace(microsecond=0).isoformat()
    out.append(_event("plus_started", at, couple, payer, meta))
    return out


def _signups_without_place(rng: random.Random, seed: int, weeks: int) -> list[RawEvent]:
    cfg = assumptions()["world"]
    start = datetime.fromisoformat(cfg["start"])
    out = []
    for week, places in enumerate(cfg["places_per_week"][:weeks]):
        for i in range(round(places / cfg["signup_to_place"]) - places):
            country = rng.choices(list(cfg["country_mix"]), list(cfg["country_mix"].values()))[0]
            tz = assumptions()["country_timezones"][country]
            at = local_moment(rng, start + timedelta(days=7 * week + rng.randrange(7), hours=12), tz)
            out.append({
                "event": "signed_up", "at": at.replace(microsecond=0).isoformat(),
                "user_id": f"usr_{seed}_s{week}_{i:04d}", "country": country, "timezone": tz,
                "source": rng.choices(list(cfg["source_mix"]), list(cfg["source_mix"].values()))[0],
                "channel": None, "consent": {"email": rng.random() < cfg["consent_email"], "push": False},
                "meta": {},
            })
    return out


def in_order(events: list[RawEvent]) -> list[RawEvent]:
    return sorted(events, key=lambda e: (datetime.fromisoformat(e["at"]), json.dumps(e, sort_keys=True)))


def generate(seed: int, weeks: int, with_demo: bool = False) -> list[RawEvent]:
    rng = random.Random(f"events-{seed}")
    events = [e for couple in build_world(seed, weeks) for e in couple_events(rng, couple)]
    events += _signups_without_place(rng, seed, weeks)
    if with_demo:
        events += [e for couple in demo_couples()["couples"] for e in couple["events"]]
    return in_order(events)


def add_chaos(events: list[RawEvent], seed: int) -> list[RawEvent]:
    """Mess up DELIVERY (duplicates, order) and drop some fields. True event times never change."""
    cfg = assumptions()["chaos"]
    rng = random.Random(f"chaos-{seed}")
    demo = {c["place_id"] for c in demo_couples()["couples"]}
    joined = sorted({e["place_id"] for e in events if e["event"] == "partner_joined"} - demo)
    orphans = set(rng.sample(joined, max(1, round(len(joined) * cfg["orphan_join"]))))
    delivered: list[tuple[datetime, int, RawEvent]] = []
    for i, event in enumerate(events):
        if event["event"] == "invite_shared" and event["place_id"] in orphans:
            continue
        body = dict(event)
        if body.get("place_id") not in demo and rng.random() < cfg["missing_timezone"]:
            body["timezone"] = None
        arrives = datetime.fromisoformat(body["at"])
        if rng.random() < cfg["out_of_order"]:
            arrives += timedelta(hours=rng.uniform(0.1, cfg["out_of_order_max_hours"]))
        delivered.append((arrives, i, body))
        if rng.random() < cfg["duplicate"]:
            delivered.append((arrives + timedelta(minutes=rng.randint(1, 60)), i, body))
    delivered.sort(key=lambda row: row[:2])
    return [body for _, _, body in delivered]


def digest(events: list[RawEvent]) -> str:
    return hashlib.sha256("\n".join(json.dumps(e, sort_keys=True) for e in events).encode()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--weeks", type=int, default=8)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "events.jsonl")
    parser.add_argument("--chaos", action="store_true")
    parser.add_argument("--no-demo", action="store_true", help="leave out the hand-built demo couples")
    args = parser.parse_args()
    events = generate(args.seed, args.weeks, with_demo=not args.no_demo)
    if args.chaos:
        events = add_chaos(events, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
    print(f"Wrote {len(events):,} SYNTHETIC events to {args.out} (sha256 {digest(events)[:12]}, chaos={args.chaos})")


if __name__ == "__main__":
    main()
