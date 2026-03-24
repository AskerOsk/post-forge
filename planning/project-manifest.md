<!-- SPLIT_MANIFEST
01-foundation
02-parsers
03-generator
04-publishers
05-agent-orchestration
END_MANIFEST -->

# PostForge — Project Manifest

## Overview

PostForge is decomposed into 5 splits following a layer-based architecture. The foundation must be built first, then parsers, generator, and publishers can be developed with some parallelism, and finally the agent orchestration layer ties everything together.

## Splits

### 01-foundation
**Purpose:** Core data models, configuration, storage layer, exceptions, and logging setup.

**Produces:**
- `src/storage/models.py` — Article, TelegramPost, LinkedInPost, PublishResult dataclasses
- `src/storage/db.py` — SQLite via aiosqlite: is_published(), mark_published(), get_history()
- `src/config.py` — Pydantic Settings from .env
- `src/exceptions.py` — Custom exception hierarchy
- Logging setup with structlog + JSON formatting
- Project structure (`src/__init__.py`, package init files)

**Dependencies:** None (this is the foundation)

### 02-parsers
**Purpose:** Blog monitoring and article extraction for Anthropic, OpenAI, and Google/DeepMind.

**Produces:**
- `src/parsers/base.py` — BaseParser ABC with fetch_articles() -> list[Article]
- `src/parsers/anthropic.py` — Anthropic blog parser
- `src/parsers/openai.py` — OpenAI blog parser
- `src/parsers/google.py` — Google/DeepMind blog parser

**Dependencies:**
- `01-foundation`: models (Article dataclass), config, exceptions, storage (deduplication check)

### 03-generator
**Purpose:** Content generation using Claude API with platform-specific formatting and AI curation logic.

**Produces:**
- `src/generator/prompts.py` — System prompts for Telegram and LinkedIn
- `src/generator/telegram.py` — TelegramFormatter: Article -> TelegramPost (500-800 chars)
- `src/generator/linkedin.py` — LinkedInFormatter: Article -> LinkedInPost (1200-1500 chars)
- AI curation logic — evaluating article relevance/importance for publishing decisions

**Dependencies:**
- `01-foundation`: models (Article, TelegramPost, LinkedInPost), config (API keys)

### 04-publishers
**Purpose:** MCP server integrations for publishing to Telegram and LinkedIn.

**Produces:**
- `src/publishers/base.py` — BasePublisher ABC with publish(post) -> PublishResult
- `src/publishers/telegram.py` — Telegram publishing via @iqai/mcp-telegram MCP server
- `src/publishers/linkedin.py` — LinkedIn publishing via linkedin-mcpserver MCP server
- MCP server configuration and connection management
- Retry logic with exponential backoff for publish operations

**Dependencies:**
- `01-foundation`: models (TelegramPost, LinkedInPost, PublishResult), config, exceptions

### 05-agent-orchestration
**Purpose:** Main agent on Claude Agent SDK that orchestrates the full pipeline, scheduling, and entrypoint.

**Produces:**
- `src/agent.py` — Main agent (orchestrates parse → curate → generate → publish)
- `src/main.py` — Entrypoint with --dry-run support
- Scheduling setup (APScheduler for local dev)
- Pipeline error handling (continue on one platform if another fails)

**Dependencies:**
- `01-foundation`: models, config, storage, exceptions
- `02-parsers`: parser classes (agent calls them to fetch articles)
- `03-generator`: formatter classes (agent calls them to generate posts)
- `04-publishers`: publisher classes (agent calls them to publish posts)

## Dependency Graph

```
01-foundation
    ├── 02-parsers
    ├── 03-generator
    ├── 04-publishers
    └── 05-agent-orchestration
            ├── depends on 02-parsers
            ├── depends on 03-generator
            └── depends on 04-publishers
```

## Execution Order

1. **01-foundation** — must be first
2. **02-parsers**, **03-generator**, **04-publishers** — can run in parallel (all only depend on 01)
3. **05-agent-orchestration** — must be last (depends on all previous splits)

## Parallel Hints

- **Group A (sequential):** 01-foundation (must be first)
- **Group B (parallel):** 02-parsers, 03-generator, 04-publishers (independent after 01)
- **Group C (sequential):** 05-agent-orchestration (depends on all)

## Cross-Cutting Concerns

- **Error handling:** All splits use custom exceptions from 01-foundation
- **Logging:** structlog with JSON formatting, configured in 01-foundation
- **Async-first:** All code uses async/await
- **Testing:** Each split should include its own tests in `tests/`
- **MCP risk:** 04-publishers is the highest-risk split due to untested MCP server integrations

## Next Steps

```bash
/deep-plan @planning/01-foundation/spec.md
/deep-plan @planning/02-parsers/spec.md        # can run parallel with 03, 04
/deep-plan @planning/03-generator/spec.md      # can run parallel with 02, 04
/deep-plan @planning/04-publishers/spec.md     # can run parallel with 02, 03
/deep-plan @planning/05-agent-orchestration/spec.md
```
