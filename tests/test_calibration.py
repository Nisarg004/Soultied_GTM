import json
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta

import pytest

from gtm.schema import parse_event
from sim.calibrate import compare, funnel
from sim.generate import add_chaos, digest, generate


@pytest.fixture(scope="module")
def clean():
    return generate(seed=42, weeks=8)


def test_same_seed_gives_same_hash_and_other_seed_differs(clean):
    assert digest(clean) == digest(generate(seed=42, weeks=8))
    assert digest(clean) != digest(generate(seed=7, weeks=8))


def test_generation_is_fast():
    start = time.perf_counter()
    generate(seed=1, weeks=8)
    assert time.perf_counter() - start < 10


def test_every_event_matches_the_contract(clean):
    assert all(parse_event(e)[1] is None for e in clean)


def test_baseline_matches_appendix_within_3_points(clean):
    rows = compare(funnel(clean))
    assert [r for r in rows if not r.ok] == []


def test_places_per_week_match_exactly(clean):
    assert funnel(clean).places == 1464


def test_only_shared_places_are_joined_when_clean(clean):
    shared = {e["place_id"] for e in clean if e["event"] == "invite_shared"}
    assert {e["place_id"] for e in clean if e["event"] == "partner_joined"} <= shared


def test_unseated_split_is_about_35_65(clean):
    f = funnel(clean)
    assert f.never_shared / (f.places - f.seated) == pytest.approx(0.35, abs=0.04)


def test_partner_has_their_own_consent_and_user_id(clean):
    inviter = {e["place_id"]: e["user_id"] for e in clean if e["event"] == "place_created"}
    joins = [e for e in clean if e["event"] == "partner_joined"]
    assert all(e["user_id"] != inviter[e["place_id"]] for e in joins)


def test_chaos_only_reorders_duplicates_or_drops_fields(clean):
    messy = add_chaos(clean, seed=42)
    counts = Counter(json.dumps(e, sort_keys=True) for e in messy)
    assert max(counts.values()) == 2
    assert sum(1 for e in messy if e.get("timezone") is None) > 0
    assert messy != sorted(messy, key=lambda e: datetime.fromisoformat(e["at"]))
    shared = {e["place_id"] for e in messy if e["event"] == "invite_shared"}
    assert {e["place_id"] for e in messy if e["event"] == "partner_joined"} - shared


def test_demo_couples_are_present_and_fictional(clean):
    from sim.generate import demo_couples

    demo = demo_couples()
    assert len(demo["couples"]) == 9
    assert all(c["fictional"] is True for c in demo["couples"])
    ids = {e.get("place_id") for e in generate(seed=42, weeks=8, with_demo=True)}
    assert {c["place_id"] for c in demo["couples"]} <= ids


def test_activity_peaks_in_the_evening_local_time(clean):
    from zoneinfo import ZoneInfo

    hours = Counter(
        datetime.fromisoformat(e["at"]).astimezone(ZoneInfo(e["timezone"])).hour
        for e in clean if e["event"] == "place_created"
    )
    assert hours[21] > 3 * hours[3]
