"""LLM provider interface. Prompts must never contain personal data (CLAUDE.md rule 2)."""
from __future__ import annotations

import os
from typing import Any, Literal, Protocol

from pydantic import BaseModel

from gtm.config import env_flag, settings

Role = Literal["writer", "judge"]


class LLMError(RuntimeError):
    """Any provider failure. Callers fall back to a hand-written template."""


class LLMResult(BaseModel):
    data: dict[str, Any]
    model: str
    input_tokens: int = 0
    output_tokens: int = 0

    def cost_usd(self) -> float:
        per_in, per_out = settings()["llm"]["price_per_mtok_usd"].get(self.model, [0.0, 0.0])
        return (self.input_tokens * per_in + self.output_tokens * per_out) / 1_000_000


class Provider(Protocol):
    name: str

    def complete_json(
        self, role: Role, prompt: str, schema: dict[str, Any], task: dict[str, Any] | None = None
    ) -> LLMResult:
        """`task` holds non-personal hints; only the mock provider reads it."""
        ...


class DownProvider:
    name = "down"

    def complete_json(
        self, role: Role, prompt: str, schema: dict[str, Any], task: dict[str, Any] | None = None
    ) -> LLMResult:
        raise LLMError("LLM_DOWN=1")


def get_provider() -> Provider:
    if env_flag("LLM_DOWN"):
        return DownProvider()
    name = os.environ.get("LLM_PROVIDER") or "mock"
    if name == "mock":
        from gtm.llm.mock import MockProvider

        return MockProvider()
    if name == "anthropic":
        from gtm.llm.anthropic import AnthropicProvider

        return AnthropicProvider()
    if name == "gemini":
        from gtm.llm.gemini import GeminiProvider

        return GeminiProvider()
    raise LLMError(f"Unknown LLM_PROVIDER: {name}")
