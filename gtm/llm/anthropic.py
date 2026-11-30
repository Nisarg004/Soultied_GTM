"""Claude provider, using structured outputs so every reply is schema-valid JSON."""
from __future__ import annotations

import json
from typing import Any

from gtm.config import settings
from gtm.llm.base import LLMError, LLMResult, Role

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AnthropicProvider:
    name = "anthropic"

    def __init__(self) -> None:
        import anthropic

        self._cfg = settings()["llm"]["anthropic"]
        self._error = anthropic.AnthropicError
        try:
            self._client = anthropic.Anthropic(timeout=settings()["llm"]["timeout_seconds"])
        except self._error as exc:
            raise LLMError(f"Claude client could not start: {type(exc).__name__}") from exc

    def complete_json(
        self, role: Role, prompt: str, schema: dict[str, Any], task: dict[str, Any] | None = None
    ) -> LLMResult:
        model = self._cfg["writer_model" if role == "writer" else "judge_model"]
        request: dict[str, Any] = {
            "model": model,
            "max_tokens": self._cfg["max_tokens"],
            "messages": [{"role": "user", "content": prompt}],
            "output_config": {"effort": self._cfg["effort"], "format": {"type": "json_schema", "schema": schema}},
        }
        try:
            if role == "writer":  # Haiku has no server-side refusal fallback
                reply = self._client.beta.messages.create(betas=[FALLBACK_BETA], fallbacks="default", **request)
            else:
                reply = self._client.messages.create(**request)
        except (self._error, TypeError) as exc:  # TypeError: the SDK found no credentials
            raise LLMError(f"Claude call failed: {type(exc).__name__}") from exc
        if reply.stop_reason != "end_turn":
            raise LLMError(f"Claude stopped early: {reply.stop_reason}")
        text = "".join(block.text for block in reply.content if block.type == "text")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise LLMError("Claude reply was not valid JSON") from exc
        return LLMResult(
            data=data, model=reply.model,
            input_tokens=reply.usage.input_tokens, output_tokens=reply.usage.output_tokens,
        )
