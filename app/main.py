"""FastAPI app: serves the web page and the vibe-check API.

Checks run as background jobs because scraping can take a few minutes; the page
polls GET /api/checks/{id} until the job is done.
"""

from __future__ import annotations

import asyncio
import logging
import os
import secrets
import uuid
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.analysis import ProviderError, analyze, get_provider
from app.config import get_settings
from app.models import CheckRequest, Job, JobStatus
from app.sample_data import SAMPLE_CONTEXT, sample_posts
from app.scraping import collect_posts
from app.scraping.apify import ApifyClient, ApifyError

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("vibecheck")

STATIC_DIR = Path(__file__).parent / "static"
MAX_JOBS = 200

app = FastAPI(title="Vibe Check", version="0.1.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

_jobs: "OrderedDict[str, Job]" = OrderedDict()
_tasks: set[asyncio.Task] = set()


def _check_access(code: str | None) -> None:
    """Optional shared access code so a public deployment can't be used to spend your credits."""
    expected = os.getenv("APP_ACCESS_CODE")
    if expected and not (code and secrets.compare_digest(code, expected)):
        raise HTTPException(status_code=401, detail="Access code required")


def _store(job: Job) -> None:
    _jobs[job.id] = job
    while len(_jobs) > MAX_JOBS:
        _jobs.popitem(last=False)


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/healthz")
async def healthz() -> dict:
    return {"ok": True}


@app.get("/api/config")
async def config() -> dict:
    s = get_settings()
    return {
        "scraping_enabled": bool(s.apify_token),
        "provider": s.llm_provider,
        "min_context_chars": s.min_context_chars,
        "max_sources": s.max_sources,
        "max_posts_per_source": s.max_posts_per_source,
        "access_code_required": bool(os.getenv("APP_ACCESS_CODE")),
        "sample_context": SAMPLE_CONTEXT,
    }


def validate_request(req: CheckRequest) -> None:
    s = get_settings()
    if len(req.context.strip()) < s.min_context_chars:
        raise HTTPException(422, f"Tell us a bit more: the context needs at least {s.min_context_chars} characters.")
    if not req.use_sample_data:
        if not req.sources:
            raise HTTPException(422, "Add at least one account, hashtag, search or post to check.")
        if len(req.sources) > s.max_sources:
            raise HTTPException(422, f"Use at most {s.max_sources} sources per check.")
        if not s.apify_token:
            raise HTTPException(422, "Live scraping isn't set up on this server (APIFY_TOKEN missing). Try the sample data.")


@app.post("/api/checks", status_code=202)
async def create_check(req: CheckRequest, x_access_code: str | None = Header(default=None)) -> dict:
    _check_access(x_access_code)
    validate_request(req)
    try:
        provider = get_provider(get_settings())
    except ProviderError as exc:
        raise HTTPException(500, str(exc)) from exc
    job = Job(id=uuid.uuid4().hex[:12], created_at=datetime.now(timezone.utc))
    _store(job)
    task = asyncio.create_task(run_check(job, req, provider))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
    return {"id": job.id}


@app.get("/api/checks/{job_id}")
async def get_check(job_id: str) -> Job:
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Check not found (it may have expired)")
    return job


async def run_check(job: Job, req: CheckRequest, provider) -> None:
    s = get_settings()
    try:
        warnings: list[str] = []
        if req.use_sample_data:
            posts = sample_posts()
        else:
            job.status, job.message = JobStatus.scraping, f"Collecting posts from {len(req.sources)} source(s)…"
            limit = req.max_posts_per_source or s.max_posts_per_source
            client = ApifyClient(s.apify_token or "", s.apify_timeout_secs)
            posts, warnings = await collect_posts(client, req.sources, limit)
            if not posts:
                raise ApifyError("No posts were found. " + " ".join(warnings))
        job.status, job.message = JobStatus.analyzing, f"Reading {len(posts)} posts…"
        job.result = await analyze(
            provider,
            req.mode,
            req.title,
            req.context,
            posts,
            batch_size=s.classify_batch_size,
            used_sample_data=req.use_sample_data,
            warnings=warnings,
        )
        job.status, job.message = JobStatus.done, "Done"
    except (ApifyError, ProviderError) as exc:
        job.status, job.error, job.message = JobStatus.failed, str(exc), "Failed"
    except Exception as exc:  # keep the job record useful instead of hanging on "analyzing"
        log.exception("check %s crashed", job.id)
        job.status, job.error, job.message = JobStatus.failed, f"Unexpected error: {exc}", "Failed"
