"""The single source of truth for event shapes (case page 11)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator


class EventName(StrEnum):
    SIGNED_UP = "signed_up"
    PLACE_CREATED = "place_created"
    INVITE_SHARED = "invite_shared"
    PARTNER_JOINED = "partner_joined"
    LETTER_OPENED = "letter_opened"
    MOVIE_NIGHT = "movie_night"
    LIMIT_REACHED = "limit_reached"
    PLUS_STARTED = "plus_started"
    WENT_QUIET = "went_quiet"


class Stage(StrEnum):
    BUILT = "BUILT"
    SHARED = "SHARED"
    SEATED = "SEATED"
    ACTIVE_WEEK1 = "ACTIVE_WEEK1"
    WEEK2 = "WEEK2"
    PLUS = "PLUS"


class SideState(StrEnum):
    NONE = "NONE"
    QUIET = "QUIET"
    CHURN_RISK = "CHURN_RISK"


class Consent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: bool = False
    push: bool = False


def valid_timezone(name: str | None) -> bool:
    if not name:
        return False
    try:
        ZoneInfo(name)
    except Exception:  # zoneinfo raises several unrelated types for bad keys
        return False
    return True


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    event: EventName
    at: AwareDatetime
    place_id: str | None = Field(default=None, min_length=1, max_length=80)
    user_id: str = Field(min_length=1, max_length=80)
    country: str | None = None
    timezone: str | None = None
    source: str | None = None
    channel: str | None = None
    consent: Consent = Consent()
    meta: dict[str, Any] = {}

    @field_validator("at")
    @classmethod
    def _to_utc(cls, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)

    @field_validator("timezone")
    @classmethod
    def _drop_unknown_zone(cls, value: str | None) -> str | None:
        return value if valid_timezone(value) else None

    @model_validator(mode="after")
    def _place_required(self) -> "Event":
        if self.place_id is None and self.event != EventName.SIGNED_UP:
            raise ValueError("place_id is required")
        return self

    def canonical(self) -> str:
        return json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))

    def key(self) -> str:
        """Idempotency key."""
        return hashlib.sha256(self.canonical().encode()).hexdigest()


def parse_event(raw: Any) -> tuple[Event | None, str | None]:
    """Return (event, None), or (None, reason). Never raises on bad input."""
    if isinstance(raw, dict) and isinstance(raw.get("event"), str) and raw["event"] not in set(EventName):
        return None, "unknown_event"
    try:
        return Event.model_validate(raw), None
    except ValidationError:
        return None, "invalid_event"


def iso(value: datetime) -> str:
    """UTC ISO text with fixed width, so it also sorts correctly as text in SQLite."""
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f+00:00")


def from_iso(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(timezone.utc)
