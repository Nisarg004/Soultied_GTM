"""Gemini provider (paid tier only: free-tier prompts may be used to improve Google's products)."""
from __future__ import annotations

import json
import os
from typing import Any

import httpx

from gtm.config import env_flag, settings
from gtm.llm.base import LLMError, LLMResult, Role

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiProvider:
    name = "gemini"

    def __init__(self) -> None:
        self._key = os.environ.get("GEMINI_API_KEY", "")
        if not self._key:
            raise LLMError("GEMINI_API_KEY is not set")
        if not env_flag("GEMINI_PAID_TIER"):
            raise LLMError("Set GEMINI_PAID_TIER=1 to confirm this key is on the paid tier")
        self._cfg = settings()["llm"]["gemini"]

    def complete_json(
        self, role: Role, prompt: str, schema: dict[str, Any], task: dict[str, Any] | None = None
    ) -> LLMResult:
        model = self._cfg["writer_model" if role == "writer" else "judge_model"]
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": schema},
        }
        try:
            reply = httpx.post(
                URL.format(model=model), json=body, headers={"x-goog-api-key": self._key},
                timeout=settings()["llm"]["timeout_seconds"],
            )
            reply.raise_for_status()
            payload = reply.json()
            data = json.loads(payload["candidates"][0]["content"]["parts"][0]["text"])
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
            raise LLMError(f"Gemini call failed: {type(exc).__name__}") from exc
        usage = payload.get("usageMetadata", {})
        return LLMResult(
            data=data, model=model, input_tokens=usage.get("promptTokenCount", 0),
            output_tokens=usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0),
        )
