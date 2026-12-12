"""Collect posts from social platforms through Apify."""

from __future__ import annotations

import asyncio
import logging

from app.models import Post, Source
from app.scraping.apify import ApifyClient, ApifyError
from app.scraping.platforms import SCRAPERS, source_label

log = logging.getLogger(__name__)


async def collect_posts(client: ApifyClient, sources: list[Source], limit: int) -> tuple[list[Post], list[str]]:
    """Scrape every source in parallel. Returns (posts, warnings).

    One failing source does not fail the whole check; it becomes a warning.
    """

    async def one(source: Source) -> tuple[list[Post], str | None]:
        scraper = SCRAPERS[source.platform]
        try:
            items = await client.run_actor(scraper.actor_id, scraper.build_input(source, limit), max_items=limit)
        except ApifyError as exc:
            log.warning("source %s failed: %s", source_label(source), exc)
            return [], f"{source_label(source)}: {exc}"
        posts = [p for p in (scraper.normalize(i, source) for i in items) if p]
        if not posts:
            return [], f"{source_label(source)}: no posts found"
        return posts, None

    results = await asyncio.gather(*(one(s) for s in sources))
    posts: list[Post] = []
    warnings: list[str] = []
    seen: set[str] = set()
    for found, warning in results:
        if warning:
            warnings.append(warning)
        for p in found:
            if p.id not in seen:
                seen.add(p.id)
                posts.append(p)
    return posts, warnings
