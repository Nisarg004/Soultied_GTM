"""Regression tests for problems found in the final code review."""
from datetime import timedelta

import pytest

from gtm import pipeline
from gtm.consent import erase_user
from gtm.llm.base import get_provider
from gtm.llm.mock import MockProvider
from gtm.pipeline import tick
from gtm.review import approve, queue
from gtm.state import ingest, load_state
from tests.conftest import T0, ev


def at(hours):
    return T0 + timedelta(hours=hours)


def test_an_expired_draft_is_never_sent_even_if_the_scan_stopped(conn):
    ingest(conn, [ev("place_created")], T0)
    tick(conn, MockProvider(), at(3))
    approve(conn, [queue(conn)[0].group_id], at(24 * 7))
    row = conn.execute("SELECT status, status_reason FROM messages").fetchone()
    assert tuple(row) == ("cancelled", "expired")
    assert conn.execute("SELECT COUNT(*) FROM outbox").fetchone()[0] == 0


def test_erasing_someone_who_is_not_a_member_leaves_the_couple_alone(conn):
    ingest(conn, [ev("place_created"), ev("invite_shared", 1), ev("partner_joined", 2, user="usr_b"),
                  ev("partner_joined", 3, user="usr_stranger")], T0)
    assert erase_user(conn, "usr_stranger", T0) == 0
    state = load_state(conn, "plc_x")
    assert state is not None and state.members() == ["usr_a", "usr_b"]
    assert "usr_stranger" not in "\n".join(conn.iterdump())
    assert ingest(conn, [ev("letter_opened", 9)], T0).accepted == 1


def test_one_failure_does_not_stop_other_couples_or_lose_the_moment(conn, monkeypatch):
    ingest(conn, [ev("place_created", place="plc_bad"), ev("place_created", place="plc_ok", user="usr_ok")], T0)
    real = pipeline._draft

    def flaky(connection, *args, **kwargs):
        if any(getattr(a, "place_id", None) == "plc_bad" for a in args):
            raise RuntimeError("boom")
        return real(connection, *args, **kwargs)

    monkeypatch.setattr(pipeline, "_draft", flaky)
    assert tick(conn, MockProvider(), at(3)).errors == 1
    assert [r["place_id"] for r in conn.execute("SELECT place_id FROM messages")] == ["plc_ok"]
    monkeypatch.setattr(pipeline, "_draft", real)
    tick(conn, MockProvider(), at(3.1))
    assert {r["place_id"] for r in conn.execute("SELECT place_id FROM messages")} == {"plc_bad", "plc_ok"}


def test_each_template_fallback_is_recorded_once(conn, monkeypatch):
    monkeypatch.setenv("LLM_DOWN", "1")
    ingest(conn, [ev("place_created")], T0)
    tick(conn, get_provider(), at(3))
    assert conn.execute("SELECT COUNT(*) FROM variants").fetchone()[0] == 1


@pytest.mark.parametrize("late_hours", [0, 1])
def test_a_draft_still_inside_its_expiry_is_sent(conn, late_hours):
    ingest(conn, [ev("place_created")], T0)
    tick(conn, MockProvider(), at(3))
    approve(conn, [queue(conn)[0].group_id], at(3 + late_hours))
    assert conn.execute("SELECT status FROM messages").fetchone()["status"] == "sent"
