from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from gtm.clock import SimClock
from gtm.config import brand, settings
from gtm.llm.base import LLMError, get_provider
from gtm.schema import Event, parse_event

CASE_EVENT = {
    "event": "invite_shared", "at": "2026-11-27T21:14:05+05:30",
    "place_id": "plc_7f3a91", "user_id": "usr_20c4e8", "country": "IN",
    "timezone": "Asia/Kolkata", "source": "reddit", "channel": "whatsapp",
    "consent": {"email": True, "push": False},
}


def test_case_page_11_event_validates():
    e = Event.model_validate(CASE_EVENT)
    assert e.event == "invite_shared"
    assert e.at == datetime(2026, 11, 27, 15, 44, 5, tzinfo=timezone.utc)


def test_unknown_event_is_rejected_with_a_reason_not_a_crash():
    event, reason = parse_event({**CASE_EVENT, "event": "teleported"})
    assert event is None and reason == "unknown_event"


def test_malformed_event_is_rejected_with_a_reason():
    assert parse_event({"event": "movie_night"}) == (None, "invalid_event")
    assert parse_event("nonsense") == (None, "invalid_event")


def test_timestamp_without_offset_is_rejected():
    with pytest.raises(ValidationError):
        Event.model_validate({**CASE_EVENT, "at": "2026-11-27T21:14:05"})


def test_unknown_timezone_is_treated_as_missing():
    assert Event.model_validate({**CASE_EVENT, "timezone": "Mars/Base"}).timezone is None


def test_place_is_optional_only_for_signed_up():
    no_place = {k: v for k, v in CASE_EVENT.items() if k != "place_id"}
    assert Event.model_validate({**no_place, "event": "signed_up"}).place_id is None
    with pytest.raises(ValidationError):
        Event.model_validate(no_place)


def test_key_is_stable_across_field_order_and_offset():
    a = Event.model_validate(CASE_EVENT)
    b = Event.model_validate({**dict(reversed(CASE_EVENT.items())), "at": "2026-11-27T15:44:05Z"})
    assert a.key() == b.key()


def test_sim_clock_speed_and_pause():
    wall = [100.0]
    start = datetime(2026, 11, 1, tzinfo=timezone.utc)
    clock = SimClock(start, speed=3600, wall=lambda: wall[0])
    wall[0] += 2
    assert clock.now() == start + timedelta(hours=2)
    clock.pause()
    wall[0] += 50
    assert clock.now() == start + timedelta(hours=2)
    clock.resume()
    wall[0] += 1
    assert clock.now() == start + timedelta(hours=3)


def test_brand_palette_is_the_case_palette():
    assert brand()["palette"]["terracotta"] == "#B8674F"
    assert len(brand()["palette"]) == 8
    assert settings()["prices"]["IN"]["yearly"] == "₹1,199"


def test_mock_is_the_default_provider(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert get_provider().name == "mock"


def test_llm_down_switch_raises(monkeypatch):
    monkeypatch.setenv("LLM_DOWN", "1")
    with pytest.raises(LLMError):
        get_provider().complete_json("writer", "x", {"type": "object"})


def test_gemini_refuses_to_start_without_the_paid_tier_flag(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.delenv("GEMINI_PAID_TIER", raising=False)
    with pytest.raises(LLMError):
        get_provider()
