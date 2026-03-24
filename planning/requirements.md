# PostForge — Requirements

## Project Description

PostForge is an automated content pipeline that monitors AI company blogs (Anthropic, OpenAI, Google/DeepMind), generates adapted posts using Claude, and publishes them to a Telegram channel and LinkedIn. The system is built on the Claude Agent SDK (Python) and MCP servers.

## Goals

1. **Automated monitoring**: Continuously track new blog posts from Anthropic, OpenAI, and Google/DeepMind
2. **Content generation**: Generate original, adapted posts (not copy-paste) with proper attribution using Claude
3. **Multi-platform publishing**: Publish to Telegram channel and LinkedIn with platform-appropriate formatting
4. **Deduplication**: Never publish the same article twice — idempotent pipeline
5. **Resilience**: If one platform fails, continue publishing to others; retry with exponential backoff

## Feature Requirements

### Parsers
- One parser per source blog (Anthropic, OpenAI, Google/DeepMind)
- All parsers inherit from a common `BaseParser` ABC
- Each parser implements `fetch_articles() -> list[Article]`
- Parsers must be idempotent — repeated runs do not create duplicates
- Use `httpx` for async HTTP requests
- Handle rate limits, timeouts, and auth failures gracefully

### Content Generator
- Generate original content — never copy article text directly
- Always include attribution to the source
- Telegram posts: 500–800 characters
- LinkedIn posts: 1200–1500 characters
- Use Claude Sonnet 4.6 for generation (cost-effective)
- Use Claude Opus 4.6 for complex tasks if needed
- Separate prompt templates per platform (`prompts.py`)

### Publishers
- Telegram publishing via `@iqai/mcp-telegram` MCP server
- LinkedIn publishing via `linkedin-mcpserver` MCP server
- Web fetching via `@anthropic/mcp-fetch` MCP server
- All publishers inherit from `BasePublisher` ABC
- Each publisher implements `publish(post) -> PublishResult`

### Storage & Deduplication
- SQLite database via `aiosqlite`
- Track published articles: `is_published()`, `mark_published()`, `get_history()`
- Store article metadata, generated posts, and publish results
- Data models as Python dataclasses: `Article`, `TelegramPost`, `LinkedInPost`, `PublishResult`

### Agent Orchestration
- Main agent built on Claude Agent SDK (`claude-agent-sdk`)
- Orchestrates the full pipeline: parse → generate → publish
- Configuration via Pydantic Settings from `.env`
- Single entrypoint via `main.py`

### Scheduling
- GitHub Actions (cron) for production scheduling
- APScheduler for local development
- Support `--dry-run` mode for preview without publishing

## Technical Constraints

- **Language**: Python 3.12+
- **Package manager**: uv (NOT pip, NOT poetry)
- **Async-first**: Use `asyncio` and `async/await` everywhere possible
- **Logging**: `structlog` with JSON formatting
- **Linting**: ruff
- **Type checking**: pyright, type hints required everywhere, no `Any` without justification
- **Testing**: pytest + pytest-asyncio, minimum 80% coverage
- **Containerization**: Docker + docker-compose
- **Line length**: 100 characters max
- **Paths**: `pathlib.Path` instead of `os.path`

## Environment Variables

All secrets stored in `.env` (never committed):
- `ANTHROPIC_API_KEY` — Claude API
- `TELEGRAM_BOT_TOKEN` — from @BotFather
- `TELEGRAM_CHANNEL_ID` — target channel ID
- `LINKEDIN_ACCESS_TOKEN` — OAuth 2.0 token
- `LINKEDIN_PERSON_ID` — author URN
- `DATABASE_URL` — SQLite path (default: `sqlite:///data/pipeline.db`)
- `LOG_LEVEL` — logging level (default: `INFO`)
