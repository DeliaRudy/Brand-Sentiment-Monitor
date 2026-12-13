"""LLM provider abstraction.

Every provider implements one method: generate_json(system, prompt, schema)
returns a dict that matches the JSON schema. The analyzer only talks to this
interface, so switching from Claude to Gemini is one env var: LLM_PROVIDER.

  LLM_PROVIDER=claude   (default) needs ANTHROPIC_API_KEY
  LLM_PROVIDER=gemini   needs GEMINI_API_KEY (or GOOGLE_API_KEY) and `pip install google-genai`
  LLM_PROVIDER=offline  no key; a simple keyword heuristic for local demos and tests
"""

from __future__ import annotations

import json
import os
from typing import Any, Protocol

from app.config import Settings


class ProviderError(RuntimeError):
    pass


class LLMProvider(Protocol):
    name: str

    async def generate_json(self, system: str, prompt: str, schema: dict[str, Any], effort: str = "medium") -> dict:
        ...


class ClaudeProvider:
    """Anthropic Claude via the official SDK, with structured JSON outputs."""

    name = "claude"

    def __init__(self, model: str, client=None):
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover
            raise ProviderError("The anthropic package is not installed") from exc
        self._anthropic = anthropic
        # Reads ANTHROPIC_API_KEY (or other configured Anthropic credentials) from the environment.
        self._client = client or anthropic.AsyncAnthropic()
        self.model = model

    async def generate_json(self, system: str, prompt: str, schema: dict[str, Any], effort: str = "medium") -> dict:
        a = self._anthropic
        try:
            response = await self._client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                system=system,
                messages=[{"role": "user", "content": prompt}],
                output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
                # If a request is declined by a safety classifier, retry on the server's default fallback model.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except a.AuthenticationError as exc:
            raise ProviderError("Claude rejected the API key; check ANTHROPIC_API_KEY") from exc
        except a.RateLimitError as exc:
            raise ProviderError("Claude rate limit reached; try again in a minute") from exc
        except a.APIStatusError as exc:
            raise ProviderError(f"Claude API error {exc.status_code}: {exc.message}") from exc
        except a.APIConnectionError as exc:
            raise ProviderError("Could not reach the Claude API") from exc

        if response.stop_reason == "refusal":
            raise ProviderError("Claude declined to analyse this content")
        if response.stop_reason == "max_tokens":
            raise ProviderError("Claude's answer was cut off; try fewer posts")
        text = "".join(b.text for b in response.content if b.type == "text")
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ProviderError("Claude returned malformed JSON") from exc


class GeminiProvider:
    """Google Gemini via the google-genai SDK. Drop-in alternative to Claude."""

    name = "gemini"

    def __init__(self, model: str):
        try:
            from google import genai  # type: ignore
        except ImportError as exc:
            raise ProviderError("Install google-genai to use LLM_PROVIDER=gemini") from exc
        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not key:
            raise ProviderError("Set GEMINI_API_KEY to use LLM_PROVIDER=gemini")
        self._client = genai.Client(api_key=key)
        self.model = model

    async def generate_json(self, system: str, prompt: str, schema: dict[str, Any], effort: str = "medium") -> dict:
        full_prompt = (
            f"{prompt}\n\nRespond with JSON only, matching this JSON schema exactly:\n{json.dumps(schema)}"
        )
        try:
            response = await self._client.aio.models.generate_content(
                model=self.model,
                contents=full_prompt,
                config={"system_instruction": system, "response_mime_type": "application/json"},
            )
        except Exception as exc:  # google-genai raises several error types
            raise ProviderError(f"Gemini API error: {exc}") from exc
        try:
            return json.loads(response.text)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ProviderError("Gemini returned malformed JSON") from exc


class OfflineProvider:
    """No-LLM fallback. The analyzer detects it and uses keyword heuristics instead."""

    name = "offline"

    async def generate_json(self, system: str, prompt: str, schema: dict[str, Any], effort: str = "medium") -> dict:
        raise ProviderError("The offline provider does not call an LLM")


def get_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider == "claude":
        return ClaudeProvider(settings.anthropic_model)
    if settings.llm_provider == "gemini":
        return GeminiProvider(settings.gemini_model)
    if settings.llm_provider == "offline":
        return OfflineProvider()
    raise ProviderError(f"Unknown LLM_PROVIDER '{settings.llm_provider}' (use claude, gemini or offline)")
