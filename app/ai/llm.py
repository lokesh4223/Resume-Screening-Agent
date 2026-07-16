"""OpenAI / LangChain LLM client wrapper."""

from __future__ import annotations

import json
from typing import Any, Optional

from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import get_settings
from app.core.exceptions import AIServiceError
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMClient:
    """Thin wrapper around OpenAI chat completions with graceful fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client = None

    @property
    def available(self) -> bool:
        return bool(self.settings.openai_api_key and self.settings.openai_api_key.startswith("sk-"))

    def _get_client(self):
        if self._client is None:
            if not self.available:
                raise AIServiceError("OpenAI API key not configured")
            from openai import OpenAI

            self._client = OpenAI(api_key=self.settings.openai_api_key)
        return self._client

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.2,
        response_json: bool = True,
    ) -> str:
        """Send a chat completion request."""
        client = self._get_client()
        kwargs: dict[str, Any] = {
            "model": self.settings.openai_model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if response_json:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = client.chat.completions.create(**kwargs)
            content = response.choices[0].message.content or ""
            return content
        except Exception as exc:
            logger.exception("llm_chat_failed", error=str(exc))
            raise AIServiceError(f"LLM request failed: {exc}") from exc

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        """Chat and parse JSON response."""
        raw = self.chat(system_prompt, user_prompt, temperature=temperature, response_json=True)
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            logger.warning("llm_json_parse_failed", raw=raw[:500])
            raise AIServiceError("Failed to parse LLM JSON response") from exc


_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
