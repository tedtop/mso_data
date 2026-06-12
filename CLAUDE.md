# mso_data — Project State & Future Plan

Status as of 2026-06-11: **Paused.** Not deleted — has real value, but lower
priority than other work right now. This file is the "pick back up here" note.

## What this project is

"Missoula Government Data RAG System" — originally a weekend project (see
`IMPLEMENTATION_PLAN.md`) to scrape Missoula City/County government websites,
build a RAG pipeline with vector embeddings (pgvector + FastAPI/Strawberry
GraphQL API), and query it semantically.

## Current state (honest assessment)

- **Scraper (`scraper/`)**: fully implemented and works (Scrapy spiders,
  anti-detection, logging, pipelines that mirror pages to `data/raw/` and
  index them in `data/raw/url_mapping.csv`).
- **`shared/`**: DB models/config — implemented.
- **`api/`, `processor/`, `embedder/`, `migrations/`**: empty stubs
  (`__init__.py` only). The RAG/embedding/GraphQL API was never built.
- **`data/raw/`**: ~2.2GB, 1,568 files already scraped (744 HTML pages, 788
  PDFs/docs) across ~18 domains, mostly `missoulacounty.gov` and
  `ci.missoula.mt.us`. This is the one genuinely valuable, hard-to-regenerate
  asset in the project.
- **`.venv/`**: 302MB, recreatable from `requirements.txt` — fine to delete
  any time to save space.

## Why the scrape is incomplete (NOT a disk space issue)

Two scrape jobs were run on 2026-02-26:

1. **County (`missoulacounty.gov`)** — completed cleanly in 80.5 min, 460
   documents.
2. **City (`ci.missoula.mt.us`)** — ran for the full 6 hours and was
   **forcibly killed** by a hardcoded `timeout=3600 * 6` in
   `run_scraper_production.py:161` (logged as `"Spider timed out after 6
   hours"`). It was still actively crawling when killed, not stuck or out of
   disk space.

Contributing factor: `DOWNLOAD_DELAY=3s` + `CONCURRENT_REQUESTS=1`
(deliberately polite crawling) means a full crawl of a large city site
needs far more than 6 hours at this pace.

A friend ran a similar scraper and reportedly got "a hell of a lot more"
data — most likely explained by a longer/no timeout, and/or using the newer
`scraper/spiders/sitemap_spider.py` (sitemap.xml-based crawling is far more
efficient than blind link-following CrawlSpider rules used by
`missoula_county.py` / `missoula_city.py`).

## Plan for next time

1. **Get more disk space first** (a bigger external drive). The original
   intent was to scrape *everything* — full completeness needs much more
   than 2.2GB given how much PDF content these sites host.
2. **Fix the artificial 6-hour cutoff** in `run_scraper_production.py:161`
   (or make it configurable/much longer) before re-running the city scrape.
3. **Prefer/finish `sitemap_spider.py`** over the blind CrawlSpider rules —
   should cover sites much faster and more completely.
4. Re-run county + city + expand to other domains already partially captured
   (missoulapublichealth.org, fairgrounds, library, etc.) for full coverage.

## Future vision: don't just build a file browser

The original plan (RAG + GraphQL API) is one option, but a more compelling
direction once there's a full dataset: use an **intelligent/thinking model**
to extract structured insights from the raw scraped documents (financial
reports, budgets, meeting minutes, planning docs, RFPs, etc.) and surface
them in a dashboard, e.g.:

- **City/county financial summaries** — budgets, spending trends, revenue
  sources, grants, contracts — pulled from financial documents and council
  minutes.
- **Business opportunities** — RFPs, procurement notices, zoning/development
  changes, permits, vacant property/land-use info that could signal
  opportunities.
- **Trends/topics over time** — what's recurring in council meetings,
  ordinances, planning decisions.

This would mean: LLM pass over `data/raw/` documents → structured
extraction (JSON) → store in Postgres (the `processor/`/`embedder/` stubs
were headed this direction anyway, just with a narrower RAG framing) →
simple dashboard for the extracted insights, not just a raw document browser.

## Notes for resuming

- `.venv` and `data/raw/processed/chunks` are gitignored — safe to delete
  for space; `data/raw` (the scraped data) is the one thing worth keeping or
  backing up if space is tight.
- There are uncommitted local changes (see `git status`) from in-progress
  work on `scraper/pipelines.py`, `scraper/settings.py`,
  `scraper/anti_detection.py`, `scraper/logging_config.py`,
  `scraper/spiders/sitemap_spider.py` — these look like the start of the
  "fix the scraper" effort described above and should be reviewed/committed
  before re-running scrapes.
