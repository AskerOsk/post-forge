# 05-agent-orchestration — Agent, Pipeline & Entrypoint

## Overview

Build the main orchestration agent using Claude Agent SDK that ties together all pipeline components: parsers → curation → generation → publishing. Includes the main entrypoint, --dry-run mode, scheduling for local dev (APScheduler), and pipeline-level error handling.

## Reference

- Full project requirements: `planning/requirements.md`
- Project architecture: `CLAUDE.md` (Architecture section)
- Interview context: `planning/deep_project_interview.md`

## What This Split Produces

### Main Agent (`src/agent.py`)
Built on `claude-agent-sdk`:
- Orchestrates the full pipeline flow:
  1. Run all parsers to fetch new articles
  2. For each new article, run AI curation (from 03-generator)
  3. For approved articles, generate platform-specific posts
  4. Publish to Telegram and/or LinkedIn (based on curation decision)
  5. Mark articles as published in storage
- Handles MCP server lifecycle (start/stop for publishers)
- Pipeline-level error handling: if one platform fails, continue with others

### Entrypoint (`src/main.py`)
- CLI entrypoint: `python -m src.main`
- `--dry-run` flag: preview what would be published without actually sending
- Initializes config, logging, database, and agent
- Graceful shutdown handling

### Local Scheduling
- APScheduler integration for local development
- Configurable run interval
- Production scheduling handled by GitHub Actions cron (outside this split — in CI config)

## Key Design Decisions

- **AI-curated pipeline:** The agent is not a simple pass-through. It uses Claude to evaluate which articles are worth publishing and to which platforms. This was a key user decision from the interview.
- **Resilient publishing:** Failure on one platform must not block the other. Each publish operation is independent.
- **Idempotent execution:** Running the pipeline multiple times produces no duplicates (storage-backed dedup).
- **Observable:** All pipeline steps are logged via structlog with enough context to debug failures.

## Pipeline Flow

```
main.py
  └── agent.py
        ├── parsers.fetch_articles()        [02-parsers]
        ├── for each article:
        │     ├── generator.curate(article)  [03-generator]
        │     ├── if approved:
        │     │     ├── generator.telegram(article)  [03-generator]
        │     │     ├── generator.linkedin(article)  [03-generator]
        │     │     ├── publisher.telegram(post)     [04-publishers]
        │     │     └── publisher.linkedin(post)     [04-publishers]
        │     └── storage.mark_published()   [01-foundation]
        └── cleanup & report
```

## Technical Constraints

- Uses `claude-agent-sdk` for agent framework
- Uses `apscheduler` for local scheduling
- Custom exceptions from 01-foundation for pipeline errors
- Tests in `tests/test_agent.py`, `tests/test_main.py`
- Integration-style tests that mock parsers, generators, and publishers

## Dependencies on Other Splits

- **01-foundation:** Models, config, storage (mark_published, is_published), exceptions, logging
- **02-parsers:** All parser classes — agent instantiates and calls them
- **03-generator:** Curation logic + formatters — agent calls them per article
- **04-publishers:** All publisher classes — agent calls them to distribute posts
