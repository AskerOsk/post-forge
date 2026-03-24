# 02-parsers — Blog Monitoring & Article Extraction

## Overview

Build parsers for three AI company blogs: Anthropic, OpenAI, and Google/DeepMind. Each parser fetches new articles, extracts structured data, and returns `Article` objects. Parsers must be idempotent — repeated runs never create duplicates (checked via storage layer from 01-foundation).

## Reference

- Full project requirements: `planning/requirements.md`
- Project architecture: `CLAUDE.md` (Architecture section)
- Interview context: `planning/deep_project_interview.md`

## What This Split Produces

### Base Parser (`src/parsers/base.py`)
Abstract base class defining the parser contract:
- `fetch_articles() -> list[Article]` — main method
- Common utilities: HTTP client setup, retry logic, HTML parsing helpers
- Uses `httpx` async client (not requests)
- Retry with exponential backoff for rate limits and timeouts

### Anthropic Blog Parser (`src/parsers/anthropic.py`)
- Parse https://www.anthropic.com/news (or RSS feed if available)
- Extract: title, URL, publication date, content summary/description
- Handle Anthropic-specific HTML structure

### OpenAI Blog Parser (`src/parsers/openai.py`)
- Parse https://openai.com/blog (or RSS feed if available)
- Extract: title, URL, publication date, content summary/description
- Handle OpenAI-specific HTML structure

### Google/DeepMind Blog Parser (`src/parsers/google.py`)
- Parse https://deepmind.google/discover/blog/ (or RSS feed if available)
- Extract: title, URL, publication date, content summary/description
- Handle Google/DeepMind-specific HTML structure

## Key Design Decisions

- **RSS-first strategy:** Prefer RSS/Atom feeds over HTML scraping where available (more stable, structured data). Fall back to HTML parsing with BeautifulSoup4 + feedparser.
- **Idempotency:** Each parser checks `storage.is_published(url)` before returning articles to avoid reprocessing.
- **Content extraction:** Parsers extract a summary/description, NOT the full article text. The generator will use MCP Fetch to get full content if needed.
- **Error isolation:** A failure in one parser should not prevent others from running.

## Technical Constraints

- `httpx` for all HTTP requests (async)
- `beautifulsoup4` for HTML parsing
- `feedparser` for RSS/Atom feeds
- Custom `ParserError` exceptions from 01-foundation
- Tests in `tests/test_parsers/` with mocked HTTP responses (use `respx`)
- Test edge cases: empty responses, invalid HTML, rate limiting, network timeouts

## Dependencies on Other Splits

- **01-foundation:** Article model, config (for any API keys/settings), exceptions (ParserError), storage (is_published for dedup)

## What Other Splits Need From This

- **05-agent-orchestration:** Calls parser.fetch_articles() to get new articles for the pipeline
