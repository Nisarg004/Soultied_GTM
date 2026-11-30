from datetime import timedelta

import pytest

from gtm.factory import Person, fill, specs
from gtm.keep import referral_stats, renewal_stats
from gtm.llm.mock import MockProvider
from gtm.pipeline import tick
from gtm.review import approve, queue
from gtm.schema import iso
from gtm.state import ingest, load_states
from tests.conftest import T0, ev


def at(hours):
    return T0 + timedelta(hours=hours)


END = 24 * 30
OFFERS = {"consent_purposes": ["couple_updates", "offers"]}


def indian_plus(*extra):
    meta = {"plan": "monthly", "expires_at": iso(at(END))}
    return [ev("place_created"), ev("invite_shared", 1), ev("partner_joined", 2, user="usr_b"),
            ev("plus_started", 10, meta=meta), *extra]


def send_renewal(conn):
    ingest(conn, indian_plus(), T0)
    tick(conn, MockProvider(), at(END - 24 * 4))
    approve(conn, [queue(conn)[0].group_id], at(END - 24 * 4))


def test_renewal_rate_waits_for_the_end_date_then_counts(conn):
    send_renewal(conn)
    states = list(load_states(conn).values())
    assert renewal_stats(states, at(END - 1)).reminded == 0
    done = renewal_stats(states, at(END + 1))
    assert (done.reminded, done.renewed, done.rate) == (1, 0, 0.0)


def test_buying_again_counts_as_renewed_and_drops_the_old_reminder(conn):
    send_renewal(conn)
    again = {"plan": "monthly", "expires_at": iso(at(END * 2))}
    ingest(conn, [ev("plus_started", END - 24, meta=again)], T0)
    done = renewal_stats(list(load_states(conn).values()), at(END + 1))
    assert (done.reminded, done.renewed) == (1, 1)


def test_renewing_while_a_reminder_waits_cancels_it(conn):
    ingest(conn, indian_plus(), T0)
    tick(conn, MockProvider(), at(END - 24 * 4))
    again = {"plan": "monthly", "expires_at": iso(at(END * 2))}
    ingest(conn, [ev("plus_started", END - 24 * 4 + 1, meta=again)], T0)
    tick(conn, MockProvider(), at(END - 24 * 4 + 2))
    row = conn.execute("SELECT status, status_reason FROM messages").fetchone()
    assert tuple(row) == ("cancelled", "no_longer_relevant")


def limit_couple(*extra, partner_country="IN", partner_tz="Asia/Kolkata"):
    letters = [ev("letter_opened", 24 * d, meta=OFFERS) for d in (9, 10, 11)]
    return [ev("place_created", meta=OFFERS), ev("invite_shared", 1, meta=OFFERS),
            ev("partner_joined", 2, user="usr_b", meta=OFFERS, country=partner_country, timezone=partner_tz),
            *letters, ev("limit_reached", 24 * 11 + 1, meta={"limit": "movie_nights", **OFFERS}), *extra]


def test_k1_shows_each_partner_their_own_countrys_price(conn):
    ingest(conn, limit_couple(partner_country="AE", partner_tz="Asia/Dubai"), T0)
    tick(conn, MockProvider(), at(24 * 11 + 1.5))
    by_role = {m.role: m.content.body for m in queue(conn)[0].messages}
    assert "₹149" in by_role["inviter"] and "$" not in by_role["inviter"]
    assert "$3.99" in by_role["partner"] and "₹" not in by_role["partner"]


def test_plus_couples_get_no_k1_through_the_whole_pipeline(conn):
    ingest(conn, limit_couple(ev("plus_started", 200, country="US", meta={"plan": "monthly"})), T0)
    tick(conn, MockProvider(), at(24 * 11 + 1.5))
    assert not [g for g in queue(conn) if g.trigger == "K1"]
    assert conn.execute("SELECT reason_code FROM decisions WHERE trigger = 'K1'").fetchone()[0] == "suppressed_already_plus"


def test_buying_plus_while_an_offer_waits_cancels_the_offer(conn):
    ingest(conn, limit_couple(), T0)
    tick(conn, MockProvider(), at(24 * 11 + 1.5))
    group = next(g for g in queue(conn) if g.trigger == "K1")
    ingest(conn, [ev("plus_started", 24 * 11 + 1.6, country="US", meta={"plan": "monthly"})], T0)
    approve(conn, [group.group_id], at(24 * 11 + 1.7))
    rows = {tuple(r) for r in conn.execute("SELECT status, status_reason FROM messages WHERE trigger = 'K1'")}
    assert rows == {("cancelled", "suppressed_already_plus")}


@pytest.mark.parametrize("moment,line", [("movie_night", "movie night"), ("letter", "letter"), ("", "two seats")])
def test_win_back_uses_the_couples_own_last_moment_without_guilt(moment, line):
    body = fill(specs()["K3"].fallback, "K3", Person(name="A"), {"last_moment": moment, "other": "B"}, "https://x").text
    assert line in body and "miss" not in body.lower() and "forgot" not in body.lower()


def test_referred_rooms_are_tracked_by_couple(conn):
    ingest(conn, [ev("place_created", place="plc_r", source="referral"),
                  ev("partner_joined", 2, place="plc_r", user="usr_b"),
                  ev("place_created", place="plc_r2", user="usr_q", source="referral"), ev("place_created", user="usr_z")], T0)
    arm = referral_stats(list(load_states(conn).values()))
    assert (arm.n, arm.seated) == (2, 1)


def test_the_referral_message_carries_a_referral_link(conn):
    nights = [ev("movie_night", 24 * d, meta=OFFERS) for d in (3, 4, 5)]
    letters = [ev("letter_opened", 24 * d + 1, meta=OFFERS) for d in (0, 3, 4)]
    ingest(conn, [ev("place_created", meta=OFFERS), ev("invite_shared", 0.2, meta=OFFERS),
                  ev("partner_joined", 0.5, user="usr_b", meta=OFFERS), *letters, *nights], T0)
    tick(conn, MockProvider(), at(24 * 5 + 1))
    k4 = next(g for g in queue(conn) if g.trigger == "K4")
    assert all("src=referral&d=" in m.content.share_text for m in k4.messages)
