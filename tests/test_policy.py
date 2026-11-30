import random
from datetime import datetime, timedelta, timezone

import pytest

from gtm.consent import erase_user, has_consent, record, withdraw
from gtm.policy import PolicyContext, decide, next_shared_start
from gtm.schema import iso, parse_event
from gtm.state import Nudge, PlaceState, fold, ingest, load_state
from gtm.triggers import Intent, find_intents, still_relevant
from tests.conftest import T0, ev

UTC = timezone.utc
DELHI, TORONTO = ("Asia/Kolkata", False), ("America/Toronto", False)
BASE = [ev("place_created"), ev("invite_shared", 1)]
SEATED = BASE + [ev("partner_joined", 5, user="usr_b")]


def state_of(*raw) -> PlaceState:
    return fold(parse_event(r)[0] for r in raw)


def at(hours: float) -> datetime:
    return T0 + timedelta(hours=hours)


def fired(state, hours) -> set[str]:
    return {i.trigger for i in find_intents(state, at(hours))}


def ctx(consent=True, sent=None) -> PolicyContext:
    return PolicyContext(consented=lambda user, channel, purpose: consent and channel == "email", sent_at=sent or {})


def intent(trigger, *users, occurrence="once"):
    return Intent(trigger=trigger, place_id="plc_x", occurrence=occurrence, user_ids=list(users), why="test")


def days(*numbers, start=5):
    return [ev("letter_opened", start + 24 * n) for n in numbers]


# --- triggers -----------------------------------------------------------------------------------

@pytest.mark.parametrize("hours,expected", [(1.9, set()), (2, {"S0"}), (71, {"S0"}), (72, set())])
def test_s0_only_for_places_never_shared(hours, expected):
    assert fired(state_of(BASE[0]), hours) == expected


@pytest.mark.parametrize("hours,expected", [(6.9, set()), (7, {"S1"}), (25, {"S2"}), (73, {"S3"}), (121, set())])
def test_s1_to_s3_count_from_the_share_then_stop(hours, expected):
    assert fired(state_of(*BASE), hours) == expected


def test_s1_is_skipped_after_s0():
    state = state_of(*BASE)
    state.nudges_sent.append(Nudge(trigger="S0", occurrence="once", at=T0))
    assert fired(state, 8) == set()
    assert fired(state, 25) == {"S2"}


def test_joining_stops_all_seat_nudges():
    for h in (6, 25, 74):
        assert not any(t.startswith("S") for t in fired(state_of(*SEATED), h))


@pytest.mark.parametrize("day,expected", [(0.5, None), (1, "W1"), (2, "W2"), (3, "W3"), (5, "W4")])
def test_week_one_plan_days(day, expected):
    assert fired(state_of(*SEATED), 5 + 24 * day) == ({expected} if expected else set())


def test_week_one_plan_skips_steps_already_done():
    assert "W1" not in fired(state_of(*SEATED, ev("letter_opened", 6)), 5 + 24)
    assert "W2" not in fired(state_of(*SEATED, ev("limit_reached", 30, meta={"limit": "games"})), 5 + 48)
    assert "W3" not in fired(state_of(*SEATED, ev("movie_night", 30)), 5 + 72)
    assert "W4" not in fired(state_of(*SEATED, *days(1, 2, 3, 4)), 5 + 24 * 5)


def test_recap_needs_something_to_recap():
    assert "W5" not in fired(state_of(*SEATED), 5 + 24 * 7)
    assert "W5" in fired(state_of(*SEATED, *days(2)), 5 + 24 * 7)


def limit_state(*extra):
    return state_of(*SEATED, *days(10, 11, 12), ev("limit_reached", 5 + 24 * 12 + 1, meta={"limit": "movie_nights"}), *extra)


LIMIT_NOW = 5 + 24 * 12 + 2


def test_k1_fires_at_a_shared_limit():
    found = [i for i in find_intents(limit_state(), at(LIMIT_NOW)) if i.trigger == "K1"]
    assert found[0].user_ids == ["usr_a", "usr_b"]


def test_k1_never_fires_when_one_partner_is_inactive():
    solo = [ev("movie_night", 5 + 24 * d) for d in (10, 11, 12)]
    state = state_of(*SEATED, *solo, ev("limit_reached", LIMIT_NOW - 1, meta={"limit": "movie_nights"}))
    assert state.active_days("usr_a", at(LIMIT_NOW), 7) >= 3
    assert "K1" not in fired(state, LIMIT_NOW)


def test_k1_waits_14_days_between_offers():
    state = limit_state()
    state.nudges_sent.append(Nudge(trigger="K1", occurrence="old", at=at(LIMIT_NOW - 24 * 13)))
    assert "K1" not in fired(state, LIMIT_NOW)
    state.nudges_sent[0].at = at(LIMIT_NOW - 24 * 15)
    assert "K1" in fired(state, LIMIT_NOW)


def test_k2_reminds_only_the_payer_in_the_last_5_days():
    end = iso(at(24 * 30))
    state = state_of(*SEATED, *days(20), ev("plus_started", 10, user="usr_b", meta={"plan": "monthly", "expires_at": end}))
    assert "K2" not in fired(state, 24 * 24)
    found = [i for i in find_intents(state, at(24 * 26)) if i.trigger == "K2"]
    assert found[0].user_ids == ["usr_b"]
    assert "K2" not in fired(state, 24 * 30)


def test_k2_never_fires_for_subscriptions_that_renew():
    state = state_of(*SEATED, ev("plus_started", 10, country="US", meta={"plan": "monthly"}))
    assert "K2" not in fired(state, 24 * 27)


def test_k3_fires_once_per_30_days_and_not_after_they_return():
    quiet = [*SEATED, *days(1), ev("went_quiet", 24 * 10)]
    assert "K3" in fired(state_of(*quiet), 24 * 10 + 1)
    assert "K3" not in fired(state_of(*quiet, ev("letter_opened", 24 * 10 + 2)), 24 * 10 + 3)
    state = state_of(*quiet)
    state.nudges_sent.append(Nudge(trigger="K3", occurrence="old", at=at(24 * 5)))
    assert "K3" not in fired(state, 24 * 10 + 1)


def test_k4_at_fire_14_or_third_movie_night_in_a_week():
    assert "K4" in fired(state_of(*SEATED, *days(*range(14))), 5 + 24 * 13 + 1)
    assert "K4" not in fired(state_of(*SEATED, *days(*range(13))), 5 + 24 * 12 + 1)
    nights = [ev("movie_night", 5 + 24 * d) for d in (8, 10, 12)]
    assert "K4" in fired(state_of(*SEATED, *nights), 5 + 24 * 12 + 1)


def test_k4_fire_moment_is_the_same_occurrence_the_next_day():
    first = [i for i in find_intents(state_of(*SEATED, *days(*range(14))), at(5 + 24 * 13 + 1)) if i.trigger == "K4"]
    second = [i for i in find_intents(state_of(*SEATED, *days(*range(15))), at(5 + 24 * 14 + 1)) if i.trigger == "K4"]
    assert first[0].occurrence == second[0].occurrence


def test_still_relevant_drops_stale_moments():
    assert not still_relevant("S0", "once", state_of(*BASE), at(3))
    assert not still_relevant("S2", "once", state_of(*SEATED), at(30))
    assert still_relevant("S2", "once", state_of(*BASE), at(30))
    assert not still_relevant("W1", "once", state_of(*SEATED, ev("letter_opened", 6)), at(40))


# --- policy rules -------------------------------------------------------------------------------

NOON = datetime(2026, 11, 3, 6, 30, tzinfo=UTC)   # 12:00 in Delhi


def test_rule_1_a_partner_who_has_not_joined_is_never_contacted():
    d = decide(intent("S1", "usr_b"), state_of(*BASE), ctx(), NOON)
    assert [(x.action, x.reason_code) for x in d] == [("reject", "recipient_not_a_user")]


def test_rule_1_property_no_decision_ever_targets_someone_who_has_not_joined():
    rng = random.Random(42)
    names = ["invite_shared", "letter_opened", "movie_night", "limit_reached", "plus_started", "went_quiet", "partner_joined"]
    acted = 0
    for _ in range(1000):
        raw = [ev("place_created")] if rng.random() < 0.95 else [ev("invite_shared")]
        for _ in range(rng.randint(0, 12)):
            name = rng.choice(names)
            user = "usr_b" if name == "partner_joined" else rng.choice(["usr_a", "usr_b", "usr_zzz"])
            raw.append(ev(name, rng.uniform(0, 700), user=user, meta={"plan": "monthly", "limit": "games"}))
        state = state_of(*raw)
        joined = {"usr_a"} | ({"usr_b"} if any(r["event"] == "partner_joined" for r in raw) else set())
        for hours in rng.sample(range(1, 800), 8):
            found = find_intents(state, at(hours))
            found.append(intent(rng.choice(["S1", "W1", "K1"]), "usr_a", "usr_b", "usr_zzz"))
            for item in found:
                for d in decide(item, state, ctx(rng.random() < 0.5), at(hours)):
                    if d.action != "reject":
                        acted += 1
                        assert d.user_id in joined
                        if not state.is_seated() or item.trigger.startswith("S"):
                            assert d.user_id == state.inviter_id
    assert acted > 500


def test_rule_2_no_consent_becomes_an_in_app_card():
    d = decide(intent("S1", "usr_a"), state_of(*BASE), ctx(consent=False), NOON)[0]
    assert (d.action, d.channel, d.reason_code) == ("send", "in_app", "no_consent_in_app")


def test_rule_2_push_is_never_used_while_it_is_off():
    context = PolicyContext(consented=lambda u, channel, p: channel == "push", sent_at={})
    assert decide(intent("S1", "usr_a"), state_of(*BASE), context, NOON)[0].channel == "in_app"


def test_rule_3_one_person_waits_until_9am_local():
    night = datetime(2026, 11, 3, 21, 40, tzinfo=UTC)   # 03:10 in Delhi
    d = decide(intent("S1", "usr_a"), state_of(*BASE), ctx(), night)[0]
    assert (d.send_at, d.deferred, d.reason_code) == (datetime(2026, 11, 4, 3, 30, tzinfo=UTC), True, "quiet_hours_deferred")


def test_rule_3_delhi_toronto_waits_for_the_shared_window():
    due = datetime(2026, 11, 21, 21, 40, tzinfo=UTC)    # 03:10 in Delhi, 16:40 in Toronto
    start = next_shared_start(due, [DELHI, TORONTO])
    assert start == datetime(2026, 11, 22, 14, 0, tzinfo=UTC)   # 19:30 in Delhi, 09:00 in Toronto


def test_rule_3_both_members_get_the_same_shared_time():
    state = state_of(*BASE, ev("partner_joined", 5, user="usr_b", country="CA", timezone="America/Toronto"))
    due = datetime(2026, 11, 21, 21, 40, tzinfo=UTC)
    d = decide(intent("W1", "usr_a", "usr_b"), state, ctx(), due)
    assert {x.send_at for x in d} == {datetime(2026, 11, 22, 14, 0, tzinfo=UTC)}


def test_rule_3_window_edges():
    assert next_shared_start(datetime(2026, 11, 3, 3, 30, tzinfo=UTC), [DELHI]) == datetime(2026, 11, 3, 3, 30, tzinfo=UTC)
    closing = datetime(2026, 11, 3, 16, 30, tzinfo=UTC)   # exactly 22:00 in Delhi
    assert next_shared_start(closing, [DELHI]) == datetime(2026, 11, 4, 3, 30, tzinfo=UTC)


def test_rule_3_guessed_zone_uses_the_stricter_window():
    ten_am = datetime(2026, 11, 3, 4, 30, tzinfo=UTC)
    assert next_shared_start(ten_am, [DELHI]) == ten_am
    assert next_shared_start(ten_am, [("Asia/Kolkata", True)]) == datetime(2026, 11, 3, 5, 30, tzinfo=UTC)


def test_rule_3_no_shared_window_splits_the_send():
    zones = [("Pacific/Auckland", True), ("Europe/London", True)]
    now = datetime(2026, 7, 6, 0, 0, tzinfo=UTC)
    assert next_shared_start(now, zones) is None
    state = state_of(
        ev("place_created", country="NZ", timezone=None), ev("invite_shared", 1, country="NZ", timezone=None),
        ev("partner_joined", 5, user="usr_b", country="GB", timezone=None))
    d = decide(intent("W1", "usr_a", "usr_b"), state, ctx(), now)
    assert len({x.send_at for x in d}) == 2 and {x.reason_code for x in d} == {"no_overlap_split"}


def test_rule_3_survives_clock_changes():
    before = datetime(2026, 11, 1, 5, 0, tzinfo=UTC)   # 01:00 in Toronto, an hour before the clocks go back
    assert next_shared_start(before, [TORONTO]) == datetime(2026, 11, 1, 14, 0, tzinfo=UTC)


def test_rule_4_second_message_moves_to_the_next_local_day():
    d = decide(intent("W2", "usr_a"), state_of(*SEATED), ctx(sent={"usr_a": [NOON - timedelta(hours=1)]}), NOON)[0]
    assert (d.send_at, d.reason_code) == (datetime(2026, 11, 4, 3, 30, tzinfo=UTC), "daily_cap_deferred")


def test_rule_4_only_three_seat_nudges_ever():
    state = state_of(*BASE)
    state.nudges_sent = [Nudge(trigger=t, occurrence="once", at=T0) for t in ("S0", "S2", "S3")]
    assert decide(intent("S1", "usr_a"), state, ctx(), NOON)[0].reason_code == "seat_cap_reached"


def test_rule_5_holdout_blocks_seat_nudges_only():
    held = state_of(*BASE)
    held.holdout = True
    d = decide(intent("S1", "usr_a"), held, ctx(), NOON)[0]
    assert (d.action, d.reason_code) == ("hold_out", "held_out")
    seated = state_of(*SEATED)
    seated.holdout = True
    assert decide(intent("W1", "usr_a"), seated, ctx(), NOON)[0].action == "send"


def test_rule_6_plus_couples_get_no_offer():
    state = limit_state(ev("plus_started", 200, country="US", meta={"plan": "monthly"}))
    k1 = [i for i in find_intents(state, at(LIMIT_NOW)) if i.trigger == "K1"][0]
    assert {d.reason_code for d in decide(k1, state, ctx(), at(LIMIT_NOW))} == {"suppressed_already_plus"}


def test_rule_6_seated_couples_get_no_seat_nudge():
    assert decide(intent("S2", "usr_a"), state_of(*SEATED), ctx(), NOON)[0].reason_code == "suppressed_already_seated"


# --- consent and erasure ------------------------------------------------------------------------

def test_event_consent_covers_updates_but_not_offers(conn):
    ingest(conn, [ev("place_created")], T0)
    assert has_consent(conn, "usr_a", "email", "couple_updates")
    assert not has_consent(conn, "usr_a", "email", "offers")
    ingest(conn, [ev("invite_shared", 1, meta={"consent_purposes": ["couple_updates", "offers"]})], T0)
    assert has_consent(conn, "usr_a", "email", "offers")


def test_unknown_user_has_no_consent(conn):
    assert not has_consent(conn, "usr_nobody", "email", "couple_updates")


def test_a_late_older_event_never_overrides_newer_consent(conn):
    ingest(conn, [ev("place_created", 0, consent={"email": False, "push": False})], T0)
    ingest(conn, [ev("movie_night", 5, consent={"email": False, "push": False})], T0)
    ingest(conn, [ev("invite_shared", 2)], T0)   # older, says yes, arrives last
    assert not has_consent(conn, "usr_a", "email", "couple_updates")


def test_withdrawal_sticks_until_the_user_opts_in_again(conn):
    ingest(conn, [ev("place_created")], T0)
    withdraw(conn, "usr_a", at(1))
    assert not has_consent(conn, "usr_a", "email", "couple_updates")
    ingest(conn, [ev("invite_shared", 2)], T0)
    assert not has_consent(conn, "usr_a", "email", "couple_updates")
    record(conn, "usr_a", "email", "couple_updates", True, at(3), "user")
    assert has_consent(conn, "usr_a", "email", "couple_updates")


def test_withdrawing_offers_keeps_updates(conn):
    ingest(conn, [ev("place_created", meta={"consent_purposes": ["couple_updates", "offers"]})], T0)
    withdraw(conn, "usr_a", at(1), purpose="offers")
    assert has_consent(conn, "usr_a", "email", "couple_updates")
    assert not has_consent(conn, "usr_a", "email", "offers")


def add_message(conn, user="usr_a", status="approved", trigger="S1", channel="email", draft="d1", place="plc_x"):
    conn.execute(
        "INSERT INTO messages (place_id, trigger, occurrence, role, user_id, channel, send_at, expires_at, created_at,"
        " status, content, provenance, why, draft_id, group_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (place, trigger, "once", "inviter", user, channel, iso(T0), iso(at(48)), iso(T0), status, "{}", "{}", "", draft, draft))
    conn.commit()


def test_withdrawal_cancels_queued_email_at_once(conn):
    ingest(conn, [ev("place_created")], T0)
    add_message(conn, status="approved", draft="d1")
    add_message(conn, status="pending", draft="d2")
    add_message(conn, status="sent", draft="d3")
    add_message(conn, status="pending", channel="in_app", draft="d4")
    assert withdraw(conn, "usr_a", at(1)) == 2
    rows = {r["draft_id"]: r["status"] for r in conn.execute("SELECT draft_id, status FROM messages")}
    assert rows == {"d1": "cancelled", "d2": "cancelled", "d3": "sent", "d4": "pending"}


def test_ledger_is_append_only(conn):
    ingest(conn, [ev("place_created")], T0)
    before = [tuple(r) for r in conn.execute("SELECT * FROM consent_ledger ORDER BY id")]
    withdraw(conn, "usr_a", at(1))
    after = [tuple(r) for r in conn.execute("SELECT * FROM consent_ledger ORDER BY id")]
    assert after[:len(before)] == before and len(after) > len(before)


def test_erasing_a_user_removes_every_trace_and_stops_their_place(conn):
    ingest(conn, [*SEATED, ev("place_created", place="plc_other", user="usr_c")], T0)
    add_message(conn, user="usr_b", draft="d9")   # sent to the partner, but names usr_a
    conn.execute("INSERT INTO profiles (user_id, name, email) VALUES ('usr_a', 'A', 'a@example.com')")
    conn.commit()
    erase_user(conn, "usr_a", T0)
    for table in ("raw_events", "consent_ledger", "profiles"):
        assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id = 'usr_a'").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 0
    assert load_state(conn, "plc_x") is None
    assert load_state(conn, "plc_other") is not None
    dump = "\n".join(conn.iterdump())
    assert "usr_a" not in dump and "a@example.com" not in dump


def test_an_erased_user_cannot_come_back_through_late_events(conn):
    ingest(conn, SEATED, T0)
    erase_user(conn, "usr_a", T0)
    result = ingest(conn, [ev("movie_night", 9), ev("letter_opened", 10, user="usr_b")], T0)
    assert result.rejected == {"user_erased": 1, "place_closed": 1}
    assert load_state(conn, "plc_x") is None
