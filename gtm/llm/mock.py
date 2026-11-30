"""Deterministic offline provider. Extended in Phase 4 (messages) and Phase 6 (Find)."""
from __future__ import annotations

from typing import Any

from gtm.llm.base import LLMError, LLMResult, Role


class MockProvider:
    name = "mock"

    def complete_json(
        self, role: Role, prompt: str, schema: dict[str, Any], task: dict[str, Any] | None = None
    ) -> LLMResult:
        raise LLMError("mock has no answer for this task")
