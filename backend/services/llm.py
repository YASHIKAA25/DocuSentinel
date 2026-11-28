import json
import logging
import time
from dataclasses import dataclass
from typing import Any

import httpx

from core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class LLMResult:
    text: str
    model: str
    latency_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    demo_mode: bool = True


class LLMProvider:
    """OpenAI-compatible provider adapter with Groq as the default and a safe local fallback."""

    @classmethod
    def _enabled(cls) -> bool:
        settings = get_settings()
        return bool(settings.genai_api_key) and not settings.runtime_demo_mode

    @classmethod
    def chat(cls, system_prompt: str, user_prompt: str, *, json_mode: bool = False) -> LLMResult:
        settings = get_settings()
        started = time.perf_counter()
        if not cls._enabled():
            return LLMResult(
                text="",
                model="local-deterministic-fallback",
                latency_ms=(time.perf_counter() - started) * 1000,
                demo_mode=True,
            )

        headers = {"Authorization": f"Bearer {settings.genai_api_key}", "Content-Type": "application/json"}
        payload: dict[str, Any] = {
            "model": settings.llm_model,
            "temperature": settings.llm_temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        try:
            response = httpx.post(
                f"{settings.llm_base_url.rstrip('/')}/chat/completions",
                headers=headers,
                json=payload,
                timeout=settings.llm_timeout_seconds,
            )
            response.raise_for_status()
            body = response.json()
            usage = body.get("usage") or {}
            return LLMResult(
                text=str(body["choices"][0]["message"]["content"]),
                model=str(body.get("model") or settings.llm_model),
                latency_ms=(time.perf_counter() - started) * 1000,
                prompt_tokens=int(usage.get("prompt_tokens") or 0),
                completion_tokens=int(usage.get("completion_tokens") or 0),
                demo_mode=False,
            )
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            logger.warning("LLM provider failed; using grounded fallback: %s", exc)
            return LLMResult(
                text="",
                model="provider-fallback",
                latency_ms=(time.perf_counter() - started) * 1000,
                demo_mode=True,
            )

    @classmethod
    def generate_structured(cls, system_prompt: str, user_prompt: str, schema: dict, fallback: dict[str, Any] | None = None) -> dict[str, Any]:
        del schema  # Provider JSON mode is intentionally kept compatible with Groq and OpenAI APIs.
        result = cls.chat(system_prompt, user_prompt, json_mode=True)
        if not result.text:
            return fallback or {}
        try:
            value = json.loads(result.text)
            if not isinstance(value, dict):
                raise ValueError("structured response must be an object")
            return value
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning("Invalid structured LLM response: %s", exc)
            return fallback or {}
