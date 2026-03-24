# 01-foundation — Core Models, Config, Storage & Infrastructure

## Overview

Set up the foundational layer that all other PostForge components depend on: data models, configuration management, SQLite storage for deduplication and history, custom exceptions, and structured logging. Also create the project package structure.

## Reference

- Full project requirements: `planning/requirements.md`
- Project architecture: `CLAUDE.md` (Architecture section)
- Interview context: `planning/deep_project_interview.md`

## What This Split Produces

### Project Structure
Create the `src/` package layout:
```
src/
├── __init__.py
├── config.py
├── exceptions.py
├── storage/
│   ├── __init__.py
│   ├── models.py
│   └── db.py
├── parsers/
│   └── __init__.py
├── generator/
│   └── __init__.py
└── publishers/
    └── __init__.py
```

### Data Models (`src/storage/models.py`)
Python dataclasses for the pipeline:
- `Article` — parsed blog article (url, title, source, content summary, published_date, etc.)
- `TelegramPost` — generated Telegram post (text 500-800 chars, article reference)
- `LinkedInPost` — generated LinkedIn post (text 1200-1500 chars, article reference)
- `PublishResult` — outcome of a publish operation (platform, success, error, timestamp)

### Configuration (`src/config.py`)
Pydantic Settings loading from `.env`:
- `ANTHROPIC_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL_ID`
- `LINKEDIN_ACCESS_TOKEN`, `LINKEDIN_PERSON_ID`
- `DATABASE_URL` (default: `sqlite:///data/pipeline.db`)
- `LOG_LEVEL` (default: `INFO`)

### Storage Layer (`src/storage/db.py`)
SQLite via `aiosqlite`:
- `is_published(article_url: str) -> bool` — deduplication check
- `mark_published(article_url: str, platform: str, result: PublishResult) -> None`
- `get_history(limit: int) -> list[dict]` — recent publish history
- Database initialization / migration on first run

### Exceptions (`src/exceptions.py`)
Custom exception hierarchy:
- `PostForgeError` (base)
- `ParserError`, `GeneratorError`, `PublisherError`
- `ConfigError`, `StorageError`
- Specific subtypes: `RateLimitError`, `AuthenticationError`, `TimeoutError`

### Logging Setup
Configure `structlog` with JSON formatting, integrated with Python's standard logging.

## Technical Constraints

- Python 3.12+, async-first
- Type hints everywhere, no bare `Any`
- `pathlib.Path` for file paths
- 100 char line length
- Tests in `tests/test_storage/`, `tests/test_config.py`, `tests/test_exceptions.py`

## Dependencies on Other Splits

None — this is the foundation.

## What Other Splits Need From This

- **02-parsers:** Article model, config, exceptions, storage (is_published)
- **03-generator:** Article/TelegramPost/LinkedInPost models, config (API key)
- **04-publishers:** TelegramPost/LinkedInPost/PublishResult models, config, exceptions
- **05-agent-orchestration:** Everything — models, config, storage, exceptions, logging
