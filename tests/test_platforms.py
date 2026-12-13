from datetime import timezone

from app.models import Source
from app.scraping.platforms import SCRAPERS, parse_date


def src(platform, kind, value):
    return Source(platform=platform, kind=kind, value=value)


def test_tiktok_inputs():
    s = SCRAPERS["tiktok"]
    assert s.build_input(src("tiktok", "hashtag", "#Sunwave Fest"), 10) == {"resultsPerPage": 10, "hashtags": ["SunwaveFest"]}
    assert s.build_input(src("tiktok", "profile", "https://www.tiktok.com/@festfam"), 5)["profiles"] == ["festfam"]
    assert s.build_input(src("tiktok", "url", "https://www.tiktok.com/@a/video/1"), 5)["postURLs"]


def test_instagram_post_url_reads_comments():
    inp = SCRAPERS["instagram"].build_input(src("instagram", "url", "https://www.instagram.com/p/ABC/"), 20)
    assert inp["resultsType"] == "comments"
    prof = SCRAPERS["instagram"].build_input(src("instagram", "profile", "@lagos.vibes"), 20)
    assert prof["directUrls"] == ["https://www.instagram.com/lagos.vibes/"]


def test_x_and_reddit_inputs():
    assert SCRAPERS["x"].build_input(src("x", "hashtag", "sunwave"), 30)["searchTerms"] == ["#sunwave"]
    assert SCRAPERS["reddit"].build_input(src("reddit", "profile", "r/festivals"), 30)["urls"] == ["https://www.reddit.com/r/festivals/"]
    assert SCRAPERS["reddit"].build_input(src("reddit", "search", "sunwave fest"), 30)["searchQuery"] == "sunwave fest"


def test_normalizers():
    s = src("tiktok", "hashtag", "x")
    p = SCRAPERS["tiktok"].normalize(
        {"id": "1", "text": "love it", "createTimeISO": "2026-11-01T10:00:00.000Z", "authorMeta": {"name": "a"}, "diggCount": 5}, s)
    assert p.author == "a" and p.likes == 5 and p.created_at.year == 2026
    x = SCRAPERS["x"].normalize({"id": "9", "fullText": "meh", "createdAt": "Fri Nov 24 17:49:36 +0000 2023",
                                 "author": {"userName": "b"}}, src("x", "search", "q"))
    assert x.created_at.tzinfo is not None and x.author == "b"
    assert SCRAPERS["x"].normalize({"noResults": True}, src("x", "search", "q")) is None
    r = SCRAPERS["reddit"].normalize({"type": "post", "id": "z", "title": "T", "body": "B", "createdAt": "2026-01-15T12:00:00.000Z"},
                                     src("reddit", "search", "q"))
    assert r.text == "T\nB"
    assert SCRAPERS["instagram"].normalize({"id": "1", "caption": ""}, src("instagram", "hashtag", "x")) is None


def test_parse_date_variants():
    assert parse_date(1700000000).tzinfo == timezone.utc
    assert parse_date(1700000000000).year == 2023
    assert parse_date("not a date") is None
