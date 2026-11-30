from datetime import datetime, timedelta, timezone

import pytest

from gtm.db import connect

T0 = datetime(2026, 11, 2, 12, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch, tmp_path):
    for name in ("LLM_PROVIDER", "LLM_DOWN", "CHAOS_BAD_DRAFT", "INGEST_TOKEN", "TEST_INBOX_ALLOWLIST", "SMTP_HOST"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("gtm.config.OUT", tmp_path / "out")


@pytest.fixture
def conn():
    connection = connect(":memory:")
    yield connection
    connection.close()


def ev(name, hours=0.0, user="usr_a", place="plc_x", **extra):
    """A raw event, `hours` after T0."""
    body = {
        "event": name, "at": (T0 + timedelta(hours=hours)).isoformat(), "place_id": place, "user_id": user,
        "country": "IN", "timezone": "Asia/Kolkata", "source": "reddit", "channel": "whatsapp",
        "consent": {"email": True, "push": False}, "meta": {},
    }
    body.update(extra)
    return body
