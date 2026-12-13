"""Per-platform Apify Actor configuration.

Each platform knows how to turn a Source (profile / hashtag / search / url) into
an Actor input, and how to turn the Actor's raw items into our Post model.
To add a platform, add a PlatformScraper subclass and register it in SCRAPERS.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

from app.models import Post, Source


def _clean_handle(value: str) -> str:
    value = value.strip()
    m = re.search(r"(?:tiktok\.com/@|instagram\.com/|x\.com/|twitter\.com/)([A-Za-z0-9._]+)", value)
    if m:
        return m.group(1)
    return value.lstrip("@").strip("/")


def _clean_tag(value: str) -> str:
    return value.strip().lstrip("#").replace(" ", "")


def _get(d: dict, path: str, default: Any = None) -> Any:
    cur: Any = d
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def _int(v: Any) -> int:
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def parse_date(v: Any) -> datetime | None:
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        ts = v / 1000 if v > 10_000_000_000 else v
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    s = str(v).strip()
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = parsedate_to_datetime(s)  # X format: "Fri Nov 24 17:49:36 +0000 2023"
        except (TypeError, ValueError):
            try:
                dt = datetime.strptime(s, "%a %b %d %H:%M:%S %z %Y")
            except ValueError:
                return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def source_label(source: Source) -> str:
    prefix = {"hashtag": "#", "profile": "@"}.get(source.kind, "")
    value = source.value if source.kind in ("url", "search") else prefix + (
        _clean_tag(source.value) if source.kind == "hashtag" else _clean_handle(source.value)
    )
    return f"{source.platform} {value}"


class PlatformScraper:
    platform: str
    actor_id: str

    def build_input(self, source: Source, limit: int) -> dict[str, Any]:
        raise NotImplementedError

    def normalize(self, item: dict, source: Source) -> Post | None:
        raise NotImplementedError

    def _post(self, source: Source, **kw: Any) -> Post | None:
        text = (kw.pop("text") or "").strip()
        if not text:
            return None
        return Post(platform=self.platform, source=source_label(source), text=text[:2000], **kw)


class TikTokScraper(PlatformScraper):
    platform = "tiktok"
    actor_id = "clockworks/tiktok-scraper"

    def build_input(self, source: Source, limit: int) -> dict[str, Any]:
        base: dict[str, Any] = {"resultsPerPage": limit}
        if source.kind == "profile":
            base["profiles"] = [_clean_handle(source.value)]
        elif source.kind == "hashtag":
            base["hashtags"] = [_clean_tag(source.value)]
        elif source.kind == "search":
            base["searchQueries"] = [source.value]
        else:
            base["postURLs"] = [source.value]
        return base

    def normalize(self, item: dict, source: Source) -> Post | None:
        return self._post(
            source,
            id=f"tt-{item.get('id')}",
            text=item.get("text"),
            author=_get(item, "authorMeta.name"),
            url=item.get("webVideoUrl"),
            created_at=parse_date(item.get("createTimeISO") or item.get("createTime")),
            likes=_int(item.get("diggCount")),
            comments=_int(item.get("commentCount")),
            shares=_int(item.get("shareCount")),
        )


class InstagramScraper(PlatformScraper):
    platform = "instagram"
    actor_id = "apify/instagram-scraper"

    def build_input(self, source: Source, limit: int) -> dict[str, Any]:
        if source.kind == "profile":
            return {"directUrls": [f"https://www.instagram.com/{_clean_handle(source.value)}/"],
                    "resultsType": "posts", "resultsLimit": limit}
        if source.kind == "hashtag":
            return {"directUrls": [f"https://www.instagram.com/explore/tags/{_clean_tag(source.value)}/"],
                    "resultsType": "posts", "resultsLimit": limit}
        if source.kind == "search":
            return {"search": source.value, "searchType": "hashtag", "searchLimit": 3,
                    "resultsType": "posts", "resultsLimit": limit}
        # A single post: what people say about it lives in the comments.
        return {"directUrls": [source.value], "resultsType": "comments", "resultsLimit": limit}

    def normalize(self, item: dict, source: Source) -> Post | None:
        return self._post(
            source,
            id=f"ig-{item.get('id') or item.get('shortCode')}",
            text=item.get("caption") or item.get("text"),
            author=item.get("ownerUsername"),
            url=item.get("url") or (f"https://www.instagram.com/p/{item['shortCode']}/" if item.get("shortCode") else None),
            created_at=parse_date(item.get("timestamp")),
            likes=_int(item.get("likesCount")),
            comments=_int(item.get("commentsCount") or item.get("repliesCount")),
        )


class XScraper(PlatformScraper):
    platform = "x"
    actor_id = "apidojo/tweet-scraper"

    def build_input(self, source: Source, limit: int) -> dict[str, Any]:
        base: dict[str, Any] = {"maxItems": limit, "sort": "Latest"}
        if source.kind == "profile":
            base["twitterHandles"] = [_clean_handle(source.value)]
        elif source.kind == "hashtag":
            base["searchTerms"] = [f"#{_clean_tag(source.value)}"]
        elif source.kind == "search":
            base["searchTerms"] = [source.value]
        else:
            base["startUrls"] = [source.value]
        return base

    def normalize(self, item: dict, source: Source) -> Post | None:
        if item.get("noResults"):
            return None
        return self._post(
            source,
            id=f"x-{item.get('id')}",
            text=item.get("fullText") or item.get("text"),
            author=_get(item, "author.userName"),
            url=item.get("url") or item.get("twitterUrl"),
            created_at=parse_date(item.get("createdAt")),
            likes=_int(item.get("likeCount")),
            comments=_int(item.get("replyCount")),
            shares=_int(item.get("retweetCount")),
        )


class RedditScraper(PlatformScraper):
    platform = "reddit"
    actor_id = "automation-lab/reddit-scraper"

    def build_input(self, source: Source, limit: int) -> dict[str, Any]:
        base: dict[str, Any] = {"maxPostsPerSource": limit, "sort": "new", "includeComments": False}
        if source.kind == "url":
            # A thread: fetch its comments, which is where the opinions are.
            return {"urls": [source.value], "includeComments": True, "maxCommentsPerPost": limit,
                    "maxPostsPerSource": 1}
        if source.kind == "profile":
            v = source.value.strip()
            if v.lower().startswith(("r/", "/r/")) or "reddit.com/r/" in v:
                name = v.rstrip("/").split("r/")[-1]
                base["urls"] = [f"https://www.reddit.com/r/{name}/"]
            else:
                base["urls"] = [f"https://www.reddit.com/user/{_clean_handle(v.replace('u/', ''))}/"]
        else:
            base["searchQuery"] = _clean_tag(source.value) if source.kind == "hashtag" else source.value
            base["sort"] = "relevance"
            base["timeFilter"] = "year"
        return base

    def normalize(self, item: dict, source: Source) -> Post | None:
        if item.get("type") not in (None, "post", "comment"):
            return None
        title = item.get("title") or ""
        body = item.get("body") or item.get("selftext") or item.get("text") or ""
        text = f"{title}\n{body}".strip() if title else body
        return self._post(
            source,
            id=f"rd-{item.get('id') or item.get('url')}",
            text=text,
            author=item.get("author"),
            url=item.get("url"),
            created_at=parse_date(item.get("createdAt")),
            likes=_int(item.get("score")),
            comments=_int(item.get("numComments")),
        )


SCRAPERS: dict[str, PlatformScraper] = {
    s.platform: s for s in (TikTokScraper(), InstagramScraper(), XScraper(), RedditScraper())
}
