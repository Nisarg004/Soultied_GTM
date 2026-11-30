"""Shared writer for Find: draft, lint, rewrite up to twice, then fall back to the template."""
from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import datetime
from functools import lru_cache
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from gtm.config import ROOT, brand, load_yaml, settings
from gtm.factory import log_usage
from gtm.llm.base import LLMError, Provider

M = TypeVar("M", bound=BaseModel)


@lru_cache
def templates() -> dict[str, Any]:
    return load_yaml(ROOT / "find" / "templates.yaml")


def json_schema(**fields: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


TEXT: dict[str, Any] = {"type": "string"}
TEXT_LIST: dict[str, Any] = {"type": "array", "items": {"type": "string"}}


def voice() -> str:
    v = brand()["voice"]
    return "\n".join(["Soultied is a shared pixel-art home for long-distance couples.",
                      "Sounds like: " + " | ".join(v["sounds_like"]), *[f"- {rule}" for rule in v["rules"]],
                      "- Never invent facts, numbers, people, quotes or features."])


def write(conn: sqlite3.Connection, provider: Provider, kind: str, prompt: str, schema: dict[str, Any],
          fallback: M, problems_in: Callable[[M], list[str]], now: datetime) -> tuple[M, str]:
    """Return the text and where it came from: a model name, or "template"."""
    note = ""
    try:
        for _ in range(settings()["limits"]["regenerations"] + 1):
            result = provider.complete_json("writer", prompt + note, schema,
                                            {"kind": kind, "sample": fallback.model_dump(mode="json")})
            log_usage(conn, f"find_{kind}", result, now)
            try:
                draft = type(fallback).model_validate(result.data)
            except ValidationError:
                note = "\n\nYour last reply didn't match the schema."
                continue
            problems = problems_in(draft)
            if not problems:
                return draft, result.model
            note = "\n\nYour last draft failed these checks: " + "; ".join(problems)
    except LLMError:
        pass
    return fallback, "template"
