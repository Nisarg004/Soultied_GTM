from datetime import timedelta
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from gtm.clock import SharedClock
from gtm.db import connect
from gtm.llm.mock import MockProvider
from gtm.pipeline import tick
from gtm.state import ingest
from tests.conftest import T0, ev

CONSOLE = Path(__file__).parents[1] / "console"
PAGES = ["app.py", "pages/1_Queue.py", "pages/2_Find.py", "pages/3_Dashboard.py", "pages/4_Audit.py", "pages/5_Doorway.py", "pages/6_Brief.py"]


@pytest.fixture
def db(monkeypatch, tmp_path):
    monkeypatch.setenv("GTM_DB", str(tmp_path / "console.db"))
    st.cache_resource.clear()
    conn = connect()
    SharedClock(conn).set(T0 + timedelta(hours=3), speed=0)
    ingest(conn, [ev("place_created", place="plc_never_shared"), ev("place_created", place="plc_2", user="usr_2")], T0)
    tick(conn, MockProvider(), T0 + timedelta(hours=3))
    yield conn
    conn.close()
    st.cache_resource.clear()


def open_page(name):
    page = AppTest.from_file(str(CONSOLE / "app.py"), default_timeout=20).run()
    return page if name == "app.py" else page.switch_page(name).run()


@pytest.mark.parametrize("name", PAGES)
def test_every_page_opens_without_errors(db, name):
    page = open_page(name)
    assert not page.exception, page.exception
    assert page.title[0].value


def test_approving_in_the_queue_sends_to_the_outbox(db):
    page = open_page("pages/1_Queue.py")
    next(b for b in page.button if b.key and b.key.startswith("yes_")).click().run()
    assert not page.exception
    assert db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0] == 1


def test_batch_approval_covers_only_its_own_group(db):
    page = open_page("pages/1_Queue.py")
    next(b for b in page.button if b.label == "Approve all 1").click().run()
    rows = {r["place_id"]: r["status"] for r in db.execute("SELECT place_id, status FROM messages")}
    assert rows == {"plc_2": "sent", "plc_never_shared": "pending"}


def test_rejecting_records_the_reason(db):
    page = open_page("pages/1_Queue.py")
    next(b for b in page.button if b.key and b.key.startswith("no_")).click().run()
    row = db.execute("SELECT status, status_reason FROM messages WHERE place_id = 'plc_never_shared'").fetchone()
    assert tuple(row) == ("rejected", "off_brand")


def test_find_page_shows_replies_after_loading_the_demo_posts(db):
    page = open_page("pages/2_Find.py")
    next(b for b in page.button if b.label.startswith("Load the 32")).click().run()
    assert not page.exception
    assert any("I'm building Soultied" in c.value for c in page.code)
    assert any("distress" in w.value for w in page.warning)
