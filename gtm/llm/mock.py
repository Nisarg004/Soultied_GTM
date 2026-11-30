"""Deterministic offline provider: on-brand drafts from mock_copy.yaml, and simple rules for scoring."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from gtm.config import env_flag, load_yaml
from gtm.llm.base import LLMError, LLMResult, Role

COPY_FILE = Path(__file__).with_name("mock_copy.yaml")


@lru_cache
def _copy() -> dict[str, Any]:
    return load_yaml(COPY_FILE)


class MockProvider:
    name = "mock"

    def complete_json(
        self, role: Role, prompt: str, schema: dict[str, Any], task: dict[str, Any] | None = None
    ) -> LLMResult:
        task = task or {}
        match task.get("kind"):
            case "judge":
                return LLMResult(data=self._score(prompt), model=self.name)
            case "message":
                return LLMResult(data=self._message(task), model=self.name)
            case "score" | "reply" | "post" | "brief":   # Find passes its own offline answer
                return LLMResult(data=task["sample"], model=self.name)
            case _:
                raise LLMError("the mock has no answer for this task")

    @staticmethod
    def _message(task: dict[str, Any]) -> dict[str, Any]:
        if task["attempt"] == 0 and env_flag("CHAOS_BAD_DRAFT"):
            return dict(_copy()["bad_draft"])
        if task["rejected"]:   # one mock draft per moment; once the founder rejects it, use the template
            raise LLMError("the mock has no other draft for this moment")
        return dict(_copy()["messages"][task["trigger"]])

    @staticmethod
    def _score(prompt: str) -> dict[str, Any]:
        ok = "!!" not in prompt.split("Draft:")[-1]
        score = 5 if ok else 2
        return {"warmth": score, "clarity": 4 if ok else 2, "fit": score,
                "reason": "warm and clear" if ok else "reads like an advert"}
