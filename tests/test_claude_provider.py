"""Checks the request we send to Claude and how responses are handled, using a mock HTTP transport."""

import asyncio
import json

import anthropic
import httpx2
import pytest

from app.analysis.providers import ClaudeProvider, ProviderError


def _message(stop_reason="end_turn", text='{"ok": true}'):
    return {
        "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
        "content": [{"type": "thinking", "thinking": "", "signature": "sig"}, {"type": "text", "text": text}],
        "stop_reason": stop_reason, "stop_sequence": None,
        "usage": {"input_tokens": 10, "output_tokens": 5},
    }


def make_provider(status=200, body=None):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx2.Response(status, json=body if body is not None else _message())

    client = anthropic.AsyncAnthropic(
        api_key="test-key", base_url="https://claude.test", max_retries=0,
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
    )
    return ClaudeProvider("claude-opus-5-5", client=client), seen


def test_sends_structured_output_request():
    provider, seen = make_provider()
    out = asyncio.run(provider.generate_json("sys", "hi", {"type": "object"}, effort="low"))
    assert out == {"ok": True}
    body = json.loads(seen[0].content)
    assert body["model"] == "claude-opus-5-5"
    assert body["output_config"] == {"effort": "low", "format": {"type": "json_schema", "schema": {"type": "object"}}}
    assert body["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in seen[0].headers["anthropic-beta"]


def test_refusal_is_reported():
    provider, _ = make_provider(body=_message("refusal", ""))
    with pytest.raises(ProviderError, match="declined"):
        asyncio.run(provider.generate_json("sys", "hi", {"type": "object"}))


def test_auth_error_is_friendly():
    provider, _ = make_provider(401, {"type": "error", "error": {"type": "authentication_error", "message": "bad"}})
    with pytest.raises(ProviderError, match="ANTHROPIC_API_KEY"):
        asyncio.run(provider.generate_json("sys", "hi", {"type": "object"}))
