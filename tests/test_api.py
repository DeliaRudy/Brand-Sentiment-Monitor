import time

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.main import app
from app.models import Source
from app.scraping import collect_posts
from app.scraping.apify import ApifyClient

LONG = "x" * 210


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "offline")
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    monkeypatch.delenv("APP_ACCESS_CODE", raising=False)


def wait(client, job_id):
    for _ in range(50):
        job = client.get(f"/api/checks/{job_id}").json()
        if job["status"] in ("done", "failed"):
            return job
        time.sleep(0.05)
    raise AssertionError("job did not finish")


def test_sample_check_runs():
    with TestClient(app) as c:
        assert c.get("/").status_code == 200
        assert c.get("/api/config").json()["scraping_enabled"] is False
        r = c.post("/api/checks", json={"context": LONG, "mode": "sentiment", "use_sample_data": True})
        assert r.status_code == 202
        job = wait(c, r.json()["id"])
        assert job["status"] == "done" and job["result"]["total_posts"] == 30


def test_context_minimum_enforced():
    with TestClient(app) as c:
        r = c.post("/api/checks", json={"context": "too short", "use_sample_data": True})
        assert r.status_code == 422 and "200" in r.json()["detail"]


def test_live_scrape_needs_token_and_sources():
    with TestClient(app) as c:
        r = c.post("/api/checks", json={"context": LONG, "sources": []})
        assert r.status_code == 422
        r = c.post("/api/checks", json={"context": LONG, "sources": [{"platform": "x", "kind": "search", "value": "a"}]})
        assert "APIFY_TOKEN" in r.json()["detail"]


def test_access_code(monkeypatch):
    monkeypatch.setenv("APP_ACCESS_CODE", "s3cret")
    with TestClient(app) as c:
        body = {"context": LONG, "use_sample_data": True}
        assert c.post("/api/checks", json=body).status_code == 401
        assert c.post("/api/checks", json=body, headers={"X-Access-Code": "s3cret"}).status_code == 202


@respx.mock
def test_collect_posts_with_partial_failure():
    import asyncio

    respx.post(url__regex=r".*/acts/apidojo~tweet-scraper/run-sync-get-dataset-items.*").mock(
        return_value=httpx.Response(200, json=[{"id": "1", "fullText": "great", "createdAt": "2026-11-01T00:00:00Z"},
                                               {"id": "1", "fullText": "dupe"}]))
    route = respx.post(url__regex=r".*/acts/clockworks~tiktok-scraper/.*").mock(return_value=httpx.Response(408))
    client = ApifyClient("tok")
    posts, warnings = asyncio.run(collect_posts(client, [
        Source(platform="x", kind="search", value="sunwave"),
        Source(platform="tiktok", kind="hashtag", value="sunwave"),
    ], 10))
    assert len(posts) == 1 and posts[0].platform == "x"
    assert len(warnings) == 1 and "tiktok" in warnings[0]
    assert route.calls[0].request.headers["Authorization"] == "Bearer tok"
