"""Request, job and result models shared by the API, scrapers and analysis."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Platform = Literal["tiktok", "instagram", "x", "reddit"]
SourceKind = Literal["profile", "hashtag", "search", "url"]
Sentiment = Literal["positive", "neutral", "negative"]


class AnalysisMode(str, Enum):
    sentiment = "sentiment"  # sentiment over time
    goal_match = "goal_match"  # how well the conversation matches the user's goal


class Source(BaseModel):
    platform: Platform
    kind: SourceKind
    value: str = Field(min_length=1, max_length=500)

    @field_validator("value")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("value cannot be blank")
        return v


class CheckRequest(BaseModel):
    title: str = Field(default="", max_length=120)
    context: str = Field(description="What the user wants checked and why. At least 200 characters.")
    mode: AnalysisMode = AnalysisMode.sentiment
    sources: list[Source] = Field(default_factory=list)
    use_sample_data: bool = False
    max_posts_per_source: int | None = Field(default=None, ge=5, le=200)


class Post(BaseModel):
    id: str
    platform: Platform
    source: str  # human label of the source it came from, e.g. "tiktok #coachella"
    text: str
    author: str | None = None
    url: str | None = None
    created_at: datetime | None = None
    likes: int = 0
    comments: int = 0
    shares: int = 0


class PostLabel(BaseModel):
    id: str
    sentiment: Sentiment
    score: float  # -1 (very negative) .. 1 (very positive)
    relevance: float  # 0..1 how relevant the post is to the user's context / goal
    themes: list[str] = Field(default_factory=list)


class LabeledPost(Post):
    sentiment: Sentiment
    score: float
    relevance: float
    themes: list[str] = Field(default_factory=list)


class TimeBucket(BaseModel):
    period: str  # ISO week start date, e.g. 2026-11-30
    positive: int = 0
    neutral: int = 0
    negative: int = 0
    avg_score: float = 0.0


class ThemeStat(BaseModel):
    theme: str
    count: int
    avg_score: float


class Insight(BaseModel):
    title: str
    detail: str


class Report(BaseModel):
    headline: str
    summary: str
    vibe_score: int  # 0..100 overall feel
    goal_alignment_score: int | None = None  # 0..100, goal_match mode only
    highlights: list[Insight] = Field(default_factory=list)  # what is going well / aligned signals
    risks: list[Insight] = Field(default_factory=list)  # concerns / gaps vs the goal
    recommendations: list[Insight] = Field(default_factory=list)


class CheckResult(BaseModel):
    mode: AnalysisMode
    title: str
    total_posts: int
    sentiment_counts: dict[str, int]
    timeline: list[TimeBucket]
    themes: list[ThemeStat]
    platforms: dict[str, int]
    report: Report
    posts: list[LabeledPost]
    provider: str
    used_sample_data: bool = False
    warnings: list[str] = Field(default_factory=list)


class JobStatus(str, Enum):
    queued = "queued"
    scraping = "scraping"
    analyzing = "analyzing"
    done = "done"
    failed = "failed"


class Job(BaseModel):
    id: str
    status: JobStatus = JobStatus.queued
    message: str = "Queued"
    created_at: datetime
    result: CheckResult | None = None
    error: str | None = None
