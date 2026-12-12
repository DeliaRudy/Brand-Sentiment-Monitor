"""App settings, read from environment variables (see .env.example)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    # Scraping
    apify_token: str | None = field(default_factory=lambda: os.getenv("APIFY_TOKEN") or None)
    apify_timeout_secs: int = field(default_factory=lambda: _int("APIFY_TIMEOUT_SECS", 240))
    max_posts_per_source: int = field(default_factory=lambda: _int("MAX_POSTS_PER_SOURCE", 40))
    max_sources: int = field(default_factory=lambda: _int("MAX_SOURCES", 8))

    # Analysis
    llm_provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", "claude").lower())
    anthropic_model: str = field(default_factory=lambda: os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5"))
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-3.8-flash"))
    classify_batch_size: int = field(default_factory=lambda: _int("CLASSIFY_BATCH_SIZE", 40))

    # Product rules
    min_context_chars: int = 200


def get_settings() -> Settings:
    return Settings()
