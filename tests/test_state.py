import random
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from gtm.api import create_app
from gtm.schema import SideState, Stage, parse_event
from gtm.state import fold, ingest, load_state, load_states, side_state
from sim.generate import add_chaos, generate
from tests.conftest import T0, ev


def events(*raw):
    return [parse_event(r)[0] for r in raw]


SEATED = [ev("place_created"), ev("invite_shared", 1), ev("partner_joined", 5, user="usr_b")]


def test_stages_advance_in_order():
    steps = SEATED + [ev("letter_opened", 30), ev("letter_opened", 5 + 24 * 8), ev("plus_started", 400)]
    expected = [Stage.BUILT, Stage.SHARED, Stage.SEATED, Stage.ACTIVE_WEEK1, Stage.WEEK2, Stage.PLUS]
    for i, stage in enumerate(expected, start=1):
        assert fold(events(*steps[:i])).stage == stage


def test_fold_does_not_depend_on_order():
    steps = events(*SEATED, ev("letter_opened", 30), ev("movie_night", 40))
    shuffled = steps[:]
    random.Random(1).shuffle(shuffled)
    assert fold(shuffled) == fold(steps)


def test_orphan_join_is_seated_and_logged():
    state = fold(events(SEATED[0], SEATED[2]))
    assert state.stage == Stage.SEATED
    assert "join_without_share" in state.anomaly_codes()


def test_second_join_or_self_join_never_replaces_the_partner():
    state = fold(events(*SEATED, ev("partner_joined", 9, user="usr_c")))
    assert state.partner_id == "usr_b" and "extra_join" in state.anomaly_codes()
    own = fold(events(SEATED[0], ev("partner_joined", 2, user="usr_a")))
    assert own.partner_id is None and own.stage == Stage.BUILT


def test_missing_timezone_is_inferred_then_replaced_by_a_real_one():
    state = fold(events(ev("place_created", timezone=None, country="CA")))
    assert (state.inviter_tz, state.inviter_tz_inferred) == ("America/Toronto", True)
    state = fold(events(ev("place_created", timezone=None, country="CA"), ev("invite_shared", 1, timezone="America/Vancouver")))
    assert (state.inviter_tz, state.inviter_tz_inferred) == ("America/Vancouver", False)


def test_letter_credits_both_partners_but_movie_night_only_its_user():
    state = fold(events(*SEATED, ev("letter_opened", 20)))
    assert state.last_active_by_user["usr_a"] == state.last_active_by_user["usr_b"]
    state = fold(events(*SEATED, ev("movie_night", 20)))
    assert state.last_active_by_user["usr_a"] > state.last_active_by_user["usr_b"]


def test_late_join_does_not_count_as_second_seat():
    late = fold(events(SEATED[0], SEATED[1], ev("partner_joined", 24 * 8, user="usr_b")))
    assert late.stage == Stage.SEATED and not late.seated_in_window()


def test_quiet_side_state_clears_when_they_return():
    quiet = fold(events(*SEATED, ev("went_quiet", 200)))
    assert side_state(quiet, T0 + timedelta(hours=201)) == SideState.QUIET
    back = fold(events(*SEATED, ev("went_quiet", 200), ev("letter_opened", 210)))
    assert side_state(back, T0 + timedelta(hours=211)) == SideState.NONE


def test_silent_seated_couple_is_churn_risk():
    state = fold(events(*SEATED))
    assert side_state(state, T0 + timedelta(hours=5 + 24 * 5)) == SideState.CHURN_RISK


def test_plus_lapses_at_expiry():
    end = (T0 + timedelta(days=30)).isoformat()
    state = fold(events(*SEATED, ev("plus_started", 10, meta={"plan": "monthly", "expires_at": end})))
    assert state.is_plus(T0 + timedelta(days=29)) and not state.is_plus(T0 + timedelta(days=31))


def test_subscription_outside_india_has_no_end_date():
    state = fold(events(*SEATED, ev("plus_started", 10, country="US", meta={"plan": "monthly"})))
    assert state.plus_until is None and state.is_plus(T0 + timedelta(days=400))


def test_fire_counts_consecutive_shared_days():
    state = fold(events(*SEATED, *[ev("letter_opened", 24 * d) for d in (1, 2, 4, 5, 6)]))
    assert state.fire_days(T0 + timedelta(days=6, hours=1)) == 3
    assert state.fire_days(T0 + timedelta(days=9)) == 0


def test_duplicates_are_ignored(conn):
    first = ingest(conn, SEATED, T0)
    again = ingest(conn, SEATED, T0)
    assert (first.accepted, again.accepted, again.duplicates) == (3, 0, 3)


def test_a_late_event_recomputes_its_place(conn):
    ingest(conn, [SEATED[0], SEATED[2]], T0)
    assert "join_without_share" in load_state(conn, "plc_x").anomaly_codes()
    ingest(conn, [SEATED[1]], T0)
    state = load_state(conn, "plc_x")
    assert state.shared_at is not None and state.anomaly_codes() == set()


def test_bad_events_do_not_block_good_ones(conn):
    result = ingest(conn, [ev("teleported"), {"junk": 1}, ev("place_created")], T0)
    assert result.accepted == 1
    assert result.rejected == {"unknown_event": 1, "invalid_event": 1}
    reasons = {r["reason"] for r in conn.execute("SELECT reason FROM rejected_events")}
    assert reasons == {"unknown_event", "invalid_event"}


def test_chaos_replay_ends_in_the_same_state(conn):
    from gtm.db import connect

    clean = generate(seed=42, weeks=3)
    messy = add_chaos(clean, seed=42)
    other = connect(":memory:")
    ingest(conn, clean, T0)
    for i in range(0, len(messy), 50):   # small batches, so late events really arrive late
        ingest(other, messy[i:i + 50], T0)
    a, b = load_states(conn), load_states(other)
    assert a.keys() == b.keys()
    for place in a:
        ours, theirs = a[place].comparable(), b[place].comparable()
        if theirs != ours:   # only places whose dropped fields can't be recovered may differ...
            assert b[place].lossy()
            for field in ("stage", "joined_at", "partner_id", "week2", "plus_until", "letters"):
                assert ours[field] == theirs[field]   # ...and never on the fields that matter


def test_api_accepts_one_or_many_and_reports_rejects(conn):
    client = TestClient(create_app(conn))
    assert client.post("/events", json=SEATED[0]).json()["accepted"] == 1
    body = client.post("/events", json=[SEATED[1], ev("nope")]).json()
    assert body["accepted"] == 1 and body["rejected"] == {"unknown_event": 1}
    assert client.get("/places/plc_x").json()["stage"] == "SHARED"
    assert client.get("/places/unknown").status_code == 404


def test_api_checks_the_token_when_one_is_set(conn, monkeypatch):
    monkeypatch.setenv("INGEST_TOKEN", "s3cret")
    client = TestClient(create_app(conn))
    assert client.post("/events", json=SEATED[0]).status_code == 401
    ok = client.post("/events", json=SEATED[0], headers={"Authorization": "Bearer s3cret"})
    assert ok.status_code == 200


@pytest.mark.parametrize("percent,expected", [(0, False), (100, True)])
def test_holdout_edges(percent, expected):
    from gtm.state import in_holdout

    assert in_holdout("plc_any", percent, {}) is expected


def test_holdout_is_stable_close_to_10_percent_and_overridable():
    from gtm.state import in_holdout

    ids = [f"plc_{i}" for i in range(5000)]
    share = sum(in_holdout(i, 10, {}) for i in ids) / len(ids)
    assert 0.08 < share < 0.12
    assert in_holdout("plc_holdout", 0, {"plc_holdout": True})
