import asyncio

from app.analysis.analyzer import analyze, build_timeline, merge_labels
from app.analysis.providers import OfflineProvider
from app.models import AnalysisMode, PostLabel
from app.sample_data import SAMPLE_CONTEXT, sample_posts


class FakeLLM:
    """Records prompts and returns canned JSON, standing in for Claude or Gemini."""

    name = "fake"

    def __init__(self):
        self.calls = []

    async def generate_json(self, system, prompt, schema, effort="medium"):
        self.calls.append((prompt, schema, effort))
        if "labels" in schema["properties"]:
            ids = [line.split('"id": "')[1].split('"')[0] for line in prompt.splitlines() if line.startswith('{"id"')]
            return {"labels": [{"id": i, "sentiment": "positive", "score": 3, "relevance": 0.9, "themes": ["Line-Up "]} for i in ids]}
        return {"headline": "h", "summary": "s", "vibe_score": 140, "goal_alignment_score": 72,
                "highlights": [{"title": "a", "detail": "b"}], "risks": [], "recommendations": []}


def test_offline_end_to_end_goal_match():
    res = asyncio.run(analyze(OfflineProvider(), AnalysisMode.goal_match, "Sunwave", SAMPLE_CONTEXT, sample_posts()))
    assert res.total_posts == len(sample_posts())
    assert sum(res.sentiment_counts.values()) == res.total_posts
    assert res.timeline and res.report.goal_alignment_score is not None
    assert res.sentiment_counts["negative"] > 0 and res.sentiment_counts["positive"] > 0


def test_llm_path_batches_and_clamps():
    llm = FakeLLM()
    res = asyncio.run(analyze(llm, AnalysisMode.sentiment, "", SAMPLE_CONTEXT, sample_posts(), batch_size=7))
    label_calls = [c for c in llm.calls if "labels" in c[1]["properties"]]
    assert len(label_calls) == 5  # 30 posts / 7 per batch
    assert all(p.score == 1.0 for p in res.posts)  # clamped from 3
    assert res.themes[0].theme == "line-up"  # normalised
    assert res.report.vibe_score == 100  # clamped from 140
    assert res.report.goal_alignment_score is None  # not goal mode
    assert "<context>" in llm.calls[-1][0] and llm.calls[-1][2] == "high"


def test_timeline_weeks_are_mondays():
    posts = sample_posts()
    labeled = merge_labels(posts, [PostLabel(id=p.id, sentiment="neutral", score=0, relevance=1) for p in posts])
    from datetime import date
    for b in build_timeline(labeled):
        assert date.fromisoformat(b.period).weekday() == 0
