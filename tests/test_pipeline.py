import json
import smtplib
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from gtm import config
from gtm.api import create_app
from gtm.clock import SharedClock
from gtm.consent import withdraw
from gtm.links import safe_soultied_url, tag
from gtm.llm.mock import MockProvider
from gtm.metrics import dashboard
from gtm.pipeline import tick
from gtm.review import approve, founder_minutes, queue, reject
from gtm.schema import iso
from gtm.state import ingest, load_state
from tests.conftest import T0, ev

NIGHT = T0 + timedelta(hours=10)   # T0 is 17:30 in Delhi, so this is 03:30


def at(hours):
    return T0 + timedelta(hours=hours)


def run(conn, hours):
    return tick(conn, MockProvider(), at(hours))


def rows(conn, sql="SELECT * FROM messages ORDER BY id"):
    return [dict(r) for r in conn.execute(sql)]


INVITE = "https://soultied.app/join/abc"
BASE = [ev("place_created", meta={"invite_url": INVITE}), ev("invite_shared", 0.1)]


def test_links_are_tagged_and_only_soultied_https_is_trusted():
    assert tag("https://soultied.app/join/a?x=1", "S1", "d9") == "https://soultied.app/join/a?x=1&src=S1&d=d9"
    for bad in ("http://soultied.app/a", "https://soultied.app.evil.com/", "https://x@soultied.app/", "javascript:1",
                "https://soultied.app/{link}", 5, None, "https://[bad"):
        assert safe_soultied_url(bad) is None


def test_nothing_is_sent_without_approval(conn):
    ingest(conn, [BASE[0]], T0)
    run(conn, 3)
    run(conn, 4)
    assert [m["status"] for m in rows(conn)] == ["pending"]
    assert rows(conn, "SELECT * FROM outbox") == []


def test_approve_sends_to_the_mock_outbox(conn):
    ingest(conn, [BASE[0]], T0)
    run(conn, 3)
    group = queue(conn)[0].group_id
    approve(conn, [group], at(3.5))
    assert rows(conn)[0]["status"] == "sent"
    assert rows(conn, "SELECT mode, channel FROM outbox") == [{"mode": "mock", "channel": "email"}]
    assert load_state(conn, "plc_x").nudges_sent[0].trigger == "S0"


def test_one_draft_per_moment_however_often_the_scan_runs(conn):
    ingest(conn, [BASE[0]], T0)
    for h in (2.5, 3, 3.5, 4):
        run(conn, h)
    assert len(rows(conn)) == 1


def test_seat_message_uses_the_couples_own_invite_link_and_a_card(conn):
    ingest(conn, BASE, T0)
    run(conn, 6.5)   # 00:00 in Delhi, so it waits until 09:00
    m = rows(conn)[0]
    content = json.loads(m["content"])
    assert f"{INVITE}?src=S1&d={m['draft_id']}" in content["share_text"]
    assert m["card_path"].endswith(".png") and m["deferred"] == 1


def test_without_an_invite_link_the_inviter_is_asked_to_paste_theirs(conn):
    ingest(conn, [ev("place_created")], T0)
    run(conn, 3)
    assert "[paste your invite link here]" in json.loads(rows(conn)[0]["content"])["share_text"]


def test_if_the_partner_joins_while_a_draft_waits_it_is_cancelled(conn):
    ingest(conn, [BASE[0]], T0)
    run(conn, 3)
    ingest(conn, [ev("partner_joined", 3.2, user="usr_b")], T0)
    approve(conn, [rows(conn)[0]["group_id"]], at(3.5))
    m = rows(conn)[0]
    assert (m["status"], m["status_reason"]) == ("cancelled", "no_longer_relevant")
    assert rows(conn, "SELECT * FROM outbox") == []


def test_a_late_approval_still_respects_quiet_hours(conn):
    ingest(conn, [BASE[0]], T0)
    run(conn, 3)
    approve(conn, [rows(conn)[0]["group_id"]], NIGHT)
    m = rows(conn)[0]
    assert m["status"] == "approved" and m["send_at"] == iso(T0 + timedelta(hours=15.5))   # 09:00 in Delhi
    tick(conn, MockProvider(), T0 + timedelta(hours=15.6))
    assert rows(conn)[0]["status"] == "sent"


def test_a_newer_nudge_replaces_a_waiting_one(conn):
    ingest(conn, BASE, T0)
    run(conn, 7)
    run(conn, 25)
    assert [(m["trigger"], m["status"], m["status_reason"]) for m in rows(conn)] == [
        ("S1", "cancelled", "superseded"), ("S2", "pending", "")]


def test_old_drafts_expire_unsent(conn):
    ingest(conn, [BASE[0]], T0)
    run(conn, 3)
    run(conn, 3 + 49)
    assert (rows(conn)[0]["status"], rows(conn)[0]["status_reason"]) == ("cancelled", "expired")


def test_consent_lost_before_sending_becomes_an_in_app_card(conn):
    ingest(conn, [BASE[0]], T0)
    run(conn, 3)
    ingest(conn, [ev("signed_up", 3.1, consent={"email": False, "push": False})], T0)
    approve(conn, [rows(conn)[0]["group_id"]], at(3.5))
    assert (rows(conn)[0]["channel"], rows(conn)[0]["status"]) == ("in_app", "sent")


def test_withdrawn_drafts_cannot_be_approved(conn):
    ingest(conn, [BASE[0]], T0)
    run(conn, 3)
    withdraw(conn, "usr_a", at(3.1))
    approve(conn, [rows(conn)[0]["group_id"]], at(3.5))
    assert rows(conn)[0]["status"] == "cancelled" and rows(conn, "SELECT * FROM outbox") == []


def test_held_out_places_are_logged_but_never_drafted(conn):
    ingest(conn, [ev("place_created", place="plc_holdout")], T0)
    run(conn, 3)
    run(conn, 4)
    assert rows(conn) == []
    assert rows(conn, "SELECT action, reason_code FROM decisions") == [{"action": "hold_out", "reason_code": "held_out"}]


def test_decision_log_has_reason_codes_and_no_user_ids(conn):
    ingest(conn, [BASE[0]], T0)
    run(conn, 3)
    text = (config.OUT / "decisions.jsonl").read_text()
    assert json.loads(text.splitlines()[0])["reason_code"] == "ok" and "usr_a" not in text


def test_both_partners_are_approved_together_in_one_group(conn):
    ingest(conn, [*BASE, ev("partner_joined", 0.5, user="usr_b")], T0)
    run(conn, 25)
    groups = queue(conn)
    assert len(groups) == 1 and {m.role for m in groups[0].messages} == {"inviter", "partner"}
    approve(conn, [groups[0].group_id], at(25.1))
    assert {m["status"] for m in rows(conn)} == {"sent"}


def test_daily_cap_holds_when_two_messages_are_approved_together(conn):
    limit = {"limit": "games"}
    letters = [ev("letter_opened", 24 * d) for d in (9, 10, 11)]
    nights = [ev("movie_night", 24 * d + 1) for d in (9, 10, 11)]
    ingest(conn, [*BASE, ev("partner_joined", 1, user="usr_b"), *letters, *nights, ev("limit_reached", 24 * 11 + 1, meta=limit)], T0)
    run(conn, 24 * 11 + 2)
    assert {m["trigger"] for m in rows(conn)} == {"K1", "K4"}
    approve(conn, [g.group_id for g in queue(conn)], at(24 * 11 + 2.1))
    status = {(m["trigger"], m["status"]) for m in rows(conn)}
    assert status == {("K1", "sent"), ("K4", "approved")}


def test_founder_edits_are_linted_and_recorded(conn):
    ingest(conn, [BASE[0]], T0)
    run(conn, 3)
    m = queue(conn)[0].messages[0]
    problems = approve(conn, [m.group_id], at(3.1), edits={m.id: {"text": "Unlock it now!!"}})
    assert "banned_phrase" in problems and rows(conn)[0]["status"] == "pending"
    assert approve(conn, [m.group_id], at(3.1), edits={m.id: {"text": "Hi there, want to send the link?"}}) == []
    sent = rows(conn)[0]
    assert sent["status"] == "sent" and json.loads(sent["provenance"])["edited_by_founder"] is True


def test_reject_needs_a_listed_reason_and_retires_bad_copy(conn):
    ingest(conn, [BASE[0]], T0)
    run(conn, 3)
    group = queue(conn)[0].group_id
    with pytest.raises(ValueError):
        reject(conn, group, "because", at(3.1))
    reject(conn, group, "too_pushy", at(3.1))
    assert (rows(conn)[0]["status"], rows(conn)[0]["status_reason"]) == ("rejected", "too_pushy")
    assert rows(conn, "SELECT retired_reason FROM variants")[0]["retired_reason"] == "too_pushy"
    run(conn, 4)
    assert len(rows(conn)) == 1


class FakeSMTP:
    sent = []

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self, **kwargs):
        pass

    def login(self, *args):
        pass

    def send_message(self, message):
        FakeSMTP.sent.append(message)


@pytest.mark.parametrize("allowlist,mode", [("me@test.dev", "email"), ("other@test.dev", "mock"), ("", "mock")])
def test_real_email_goes_only_to_allow_listed_inboxes(conn, monkeypatch, allowlist, mode):
    FakeSMTP.sent = []
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    monkeypatch.setenv("SMTP_HOST", "smtp.test.dev")
    monkeypatch.setenv("SMTP_FROM", "hello@test.dev")
    monkeypatch.setenv("TEST_INBOX_ALLOWLIST", allowlist)
    conn.execute("INSERT INTO profiles (user_id, name, email) VALUES ('usr_a', 'Aanya', 'me@test.dev')")
    conn.commit()
    ingest(conn, [BASE[0]], T0)
    run(conn, 3)
    approve(conn, [queue(conn)[0].group_id], at(3.1))
    assert rows(conn, "SELECT mode FROM outbox")[0]["mode"] == mode
    assert len(FakeSMTP.sent) == (1 if mode == "email" else 0)
    if FakeSMTP.sent:
        assert FakeSMTP.sent[0]["To"] == "me@test.dev" and "Stop these emails" in FakeSMTP.sent[0].get_body().get_content()


def test_clock_pauses_for_a_demo_draft_and_resumes_after_approval(conn):
    clock = SharedClock(conn)
    clock.set(at(3), speed=1)
    ingest(conn, [ev("place_created", place="plc_never_shared")], T0)
    tick(conn, MockProvider(), clock.now(), clock)
    assert clock.paused()
    approve(conn, [queue(conn)[0].group_id], clock.now(), clock=clock)
    assert not clock.paused()


def test_founder_minutes_ignore_long_breaks(conn):
    for wall in (0, 30, 60, 3600, 3630):
        conn.execute("INSERT INTO founder_actions (wall_at, kind) VALUES (?, 'approve')", (wall,))
    conn.execute("INSERT INTO founder_actions (wall_at, kind, minutes, channel) VALUES (0, 'find_session', 20, 'reddit')")
    minutes = founder_minutes(conn)
    assert minutes["review"] == pytest.approx(1.5) and minutes["find"] == 20


def test_dashboard_counts_couples_and_admits_small_samples(conn):
    ingest(conn, [*BASE, ev("partner_joined", 5, user="usr_b"), ev("letter_opened", 5 + 24 * 8),
                  ev("place_created", place="plc_2", user="usr_z"), ev("place_created", place="plc_3", user="usr_y"),
                  ev("invite_shared", 1, place="plc_3", user="usr_y")], T0)
    d = dashboard(conn, at(24 * 30))
    assert d.funnel == {"built": 3, "never_shared": 1, "shared_not_joined": 1, "seated": 1, "week2": 1, "plus": 0}
    assert sum(w.whole for w in d.weeks) == 1
    assert d.lift is None


def test_lift_only_counts_places_built_since_the_machine_started(conn):
    conn.execute("INSERT INTO kv (key, value) VALUES ('machine_started_at', ?)", (iso(at(100)),))
    conn.commit()
    ingest(conn, [ev("place_created", 1), ev("place_created", 101, place="plc_new", user="usr_n")], T0)
    d = dashboard(conn, at(24 * 20))
    assert d.treated.n + d.holdout.n == 1


def test_api_runs_ticks_shows_cards_withdraws_and_erases(conn):
    client = TestClient(create_app(conn))
    SharedClock(conn).set(at(3), speed=0)
    client.post("/events", json=ev("place_created", consent={"email": False, "push": False}))
    assert client.post("/tick").json()["drafted"] == 1
    approve(conn, [queue(conn)[0].group_id], at(3))
    assert len(client.get("/cards/usr_a").json()) == 1
    assert client.post("/consent/withdraw", json={"user_id": "usr_a"}).json() == {"cancelled": 0}
    assert client.delete("/users/usr_a").json() == {"places_closed": 1}
    assert client.get("/cards/usr_a").json() == []


def test_only_seat_emails_mention_an_attached_room_card():
    from gtm.factory import Person, fill, specs

    facts = {"other": "Rohan", "last_moment": "letter"}
    seat = fill(specs()["S1"].fallback, "S1", Person(name="A", country="IN"), facts, "https://x")
    ask = fill(specs()["K4"].fallback, "K4", Person(name="A", country="IN"), facts, "https://x")
    assert "picture of your room" in seat.body and "picture of your room" not in ask.body
    assert seat.share_text in seat.body and ask.share_text in ask.body


def test_plus_rate_only_counts_couples_who_had_30_days(conn):
    def couple(i, joined_h):
        a, b, p = f"usr_{i}a", f"usr_{i}b", f"plc_{i}"
        return [ev("place_created", joined_h - 2, user=a, place=p), ev("invite_shared", joined_h - 1, user=a, place=p),
                ev("partner_joined", joined_h, user=b, place=p), ev("letter_opened", joined_h + 24 * 8, user=a, place=p)]

    bought = ev("plus_started", 24 * 20, user="usr_1a", place="plc_1", country="US", meta={"plan": "monthly"})
    ingest(conn, [*couple(1, 5), bought, *couple(2, 24 * 20)], T0)
    assert dashboard(conn, at(24 * 32)).plus_per_100_week2 == 100   # plc_2 hasn't had its 30 days yet
