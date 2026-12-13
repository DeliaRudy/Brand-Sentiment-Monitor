# Vibe Check (Brand Sentiment Monitor)

A small web app that tells you how people really feel about **anything**: a festival, a business, a brand, a person. You describe the subject and your goals, point it at social accounts, hashtags, searches or posts, and it returns either:

- **Vibe over time**: weekly sentiment, what's driving each shift, risks and what to do next.
- **Goal match**: how well the online conversation shows you hitting your goals, with a 0-100 alignment score, where you're on track, the gaps, and recommendations.

Posts are collected with [Apify](https://apify.com) scrapers (TikTok, Instagram, X, Reddit) and read by an LLM (Claude by default, Gemini as a drop-in alternative).

![Results page](docs/screenshot-results.png)

This started as a Colab prototype presented at PyCon Africa 2025. The original notebook is in [`notebooks/`](notebooks/Brand_Sentiment_Analysis.ipynb) and the talk slides are in [`docs/`](docs/).

## How it works

1. **Context** (at least 200 characters): what the subject is, who it's for, and what success looks like.
2. **Sources**: up to 8 accounts, hashtags, search terms or post links. For a post link, the app reads the comments.
3. **Scrape**: each source runs an Apify Actor in parallel (`app/scraping/platforms.py`). A source that fails becomes a warning, not a failed check.
4. **Label**: the LLM labels every post with sentiment, a -1 to +1 score, relevance to your context, and themes (batched, low effort).
5. **Aggregate**: weekly timeline, theme stats and platform mix are computed in Python.
6. **Report**: the LLM writes the headline, summary, scores, highlights, risks and recommendations for the chosen mode.

| Platform | Apify Actor | Account | Hashtag | Search | Post link |
|---|---|---|---|---|---|
| TikTok | `clockworks/tiktok-scraper` | ✓ | ✓ | ✓ | the video |
| Instagram | `apify/instagram-scraper` | ✓ | ✓ | ✓ (hashtags) | its comments |
| X / Twitter | `apidojo/tweet-scraper` | ✓ | ✓ | ✓ | the tweet / thread |
| Reddit | `automation-lab/reddit-scraper` | user or `r/subreddit` | as search | ✓ | its comments |

Apify bills per result on these Actors; `MAX_POSTS_PER_SOURCE` caps every run.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # add APIFY_TOKEN and ANTHROPIC_API_KEY
set -a && source .env && set +a
uvicorn app.main:app --reload
```

Open http://localhost:8000. No keys yet? Run with `LLM_PROVIDER=offline` and tick **use sample posts** to click through the whole flow with a fictional festival and a keyword heuristic.

Tests: `pytest`

## Configuration

| Variable | Default | What it does |
|---|---|---|
| `APIFY_TOKEN` | | Enables live scraping. Without it only sample data works. |
| `LLM_PROVIDER` | `claude` | `claude`, `gemini` or `offline` |
| `ANTHROPIC_API_KEY` | | Needed for `claude` |
| `ANTHROPIC_MODEL` | `claude-opus-5-5` | Claude model |
| `GEMINI_API_KEY` | | Needed for `gemini` (also `pip install google-genai`) |
| `GEMINI_MODEL` | `gemini-3.8-flash` | Gemini model |
| `MAX_POSTS_PER_SOURCE` | `40` | Cost and speed cap per source |
| `MAX_SOURCES` | `8` | Sources per check |
| `APP_ACCESS_CODE` | | If set, people must enter this code to run a check, so strangers can't spend your credits |

### Switching to Gemini

All LLM calls go through `generate_json()` in `app/analysis/providers.py`. Set `LLM_PROVIDER=gemini` and `GEMINI_API_KEY`, and add `google-genai` to `requirements.txt`. To add another model, write a class with the same method and register it in `get_provider()`.

## Deploy

The app is one Docker container with no database.

**Render (recommended):** push to GitHub, then in Render choose **New → Blueprint** and pick this repo. `render.yaml` sets everything up; paste `APIFY_TOKEN`, `ANTHROPIC_API_KEY` and (recommended) `APP_ACCESS_CODE` when asked. The free plan sleeps when idle; use Starter to keep it always on.

**Anywhere else (Railway, Fly.io, Cloud Run, a VPS):**

```bash
docker build -t vibe-check .
docker run -p 8000:8000 --env-file .env vibe-check
```

Run a single instance: check results are kept in memory for now (see the roadmap).

## API

- `POST /api/checks` with `{ "title", "context", "mode": "sentiment" | "goal_match", "sources": [{ "platform", "kind", "value" }], "use_sample_data" }` returns `{ "id" }`
- `GET /api/checks/{id}` returns the job status and, when done, the full result
- `GET /api/config`, `GET /healthz`

## Roadmap

See [docs/PRODUCT_PLAN.md](docs/PRODUCT_PLAN.md).
