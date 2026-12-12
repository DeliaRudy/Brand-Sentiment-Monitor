# Vibe Check: product plan

## Who it's for

Small teams who need to know how they're landing online but don't have a social listening budget: festival and event organisers, local businesses, marketing and comms people, agencies, talent managers, and researchers.

## The core promise

"Tell us what you're trying to achieve, show us where people are talking, and we'll tell you whether it's working." The 200-character context requirement is the product's edge: generic tools measure positive or negative; Vibe Check measures against *your* goals.

## MVP (this release)

- Paste context (200+ characters), add up to 8 sources across TikTok, Instagram, X and Reddit.
- Two modes: vibe over time, and goal match.
- Results: headline, vibe score, goal alignment score, weekly sentiment chart, theme chart, highlights, risks, recommendations, every post with its label.
- Export CSV, JSON, or print to PDF.
- Sample data so anyone can try it without keys.
- Claude for analysis, Gemini swappable via one env var.
- One-container deploy to Render, with an optional access code.

## Next (v0.2): make it sticky

1. **Saved checks**: Postgres (or SQLite on a volume) instead of memory; shareable result links.
2. **Re-run and compare**: run the same check weekly; show change since last time.
3. **Alerts**: email or WhatsApp when negative sentiment spikes or a theme suddenly grows.
4. **Background job queue**: move scraping to Apify's async runs plus webhooks so long runs and many users scale beyond one instance.
5. **Better time coverage**: date-range filters per source so "over time" means a chosen window, not just what the scraper returns.

## Later (v0.3+): make it a business

- Accounts and teams (magic-link sign-in).
- Competitor mode: two or three subjects side by side.
- More sources: YouTube comments, Facebook pages, Google Maps and TripAdvisor reviews, news.
- Branded PDF reports for agencies.
- Templates: "festival post-mortem", "restaurant reputation", "campaign launch", "public figure".
- Pricing: free tier with sample data and a few checks; paid plans by checks per month (Apify and LLM costs scale per post, so price per post scanned).
- Local language support (e.g. Shona, Swahili, Yoruba, Afrikaans posts) and region-aware analysis.

## Risks and how we handle them

| Risk | Mitigation |
|---|---|
| Scraper breakage when platforms change | Actors are configured in one file; swap Actors without touching the rest. One failing source becomes a warning. |
| Cost runaway on a public deployment | `MAX_POSTS_PER_SOURCE`, `MAX_SOURCES`, Apify `maxItems`, optional `APP_ACCESS_CODE`. Add per-user quotas with accounts. |
| Prompt injection inside scraped posts | Posts are passed as data inside tagged blocks, the system prompt tells the model never to follow them, and outputs are schema-constrained JSON. |
| Thin data giving confident-sounding reports | The report is instructed to flag low confidence; the UI shows post counts per platform. |
| Platform terms of service | Only public data, via Apify; no logins. Review each platform's terms before selling commercially. |
