# Architecture

## Design principles

1. **Modularity** — Each component (parser, generator, publisher) is independent and replaceable. Adding a new source or platform requires only implementing one new class.

2. **Async-first** — All I/O operations are async. The pipeline can fetch from multiple sources concurrently.

3. **Idempotency** — Running the pipeline multiple times produces the same result. The deduplication layer ensures no duplicate posts.

4. **Fail-safe** — Failure in one component doesn't cascade. If Telegram publish fails, LinkedIn publish still proceeds.

5. **Observable** — Every step is logged with structured data for debugging and monitoring.

## Component overview

### Parsers (`src/parsers/`)

Each parser implements `BaseParser` with a single method: `fetch_articles() -> list[Article]`.

Parsers are responsible for:
- Checking the source for new articles (RSS or scraping)
- Extracting structured content (title, body, author, date)
- Normalizing HTML to clean text
- Handling source-specific quirks (different HTML structures, pagination)

**Strategy**: Try RSS first (cheaper, faster). Fall back to HTML scraping if RSS is unavailable or missing content.

### Generator (`src/generator/`)

The generator uses Claude API to transform articles into platform-specific posts.

Two formatters:
- `TelegramFormatter` — Russian, casual, 500-800 chars, emoji-rich
- `LinkedInFormatter` — English, professional, 1200-1500 chars, with hashtags

Each formatter:
1. Builds a prompt from the template + article data
2. Calls Claude Sonnet 4.6 via the Anthropic SDK
3. Validates the response (length, format, attribution)
4. Returns a `GeneratedPost` dataclass

### Publishers (`src/publishers/`)

Publishers handle the actual API calls to platforms via MCP servers.

- `TelegramPublisher` — uses `@iqai/mcp-telegram` MCP server
- `LinkedInPublisher` — uses LinkedIn API via MCP server

Each publisher:
1. Receives a `GeneratedPost`
2. Formats it for the platform API
3. Sends via MCP tool call
4. Returns a `PublishResult` with status and metadata

### Storage (`src/storage/`)

SQLite database with three tables mirroring the data models:
- `articles` — all fetched articles
- `generated_posts` — all generated content
- `publish_results` — all publish attempts

Key queries:
- `is_published(url)` — deduplication check
- `mark_published(article, post, result)` — record successful publish
- `get_history(limit)` — recent publish history

### Agent (`src/agent.py`)

The orchestration layer using Claude Agent SDK. The agent:

1. Initializes MCP servers (Telegram, Fetch)
2. Runs parsers concurrently
3. Filters out already-published articles
4. For each new article: generate posts → publish → record results
5. Logs a summary of the run

The agent uses custom MCP tools defined as Python functions:
- `fetch_blog` — wraps the parser logic as an MCP tool
- `publish_telegram` — wraps Telegram publishing
- `publish_linkedin` — wraps LinkedIn publishing

## Data flow

```
                    ┌─────────────┐
                    │  Cron / CLI │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │   agent.py  │
                    │  (Agent SDK)│
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
        ┌─────▼────┐ ┌────▼─────┐ ┌───▼──────┐
        │anthropic  │ │ openai   │ │ google   │
        │_parser.py │ │_parser.py│ │_parser.py│
        └─────┬────┘ └────┬─────┘ └───┬──────┘
              │            │            │
              └────────────┼────────────┘
                           │
                    ┌──────▼──────┐
                    │   db.py     │
                    │ (dedup check│
                    └──────┬──────┘
                           │ new articles only
                           │
              ┌────────────┼────────────┐
              │                         │
        ┌─────▼──────┐          ┌──────▼───────┐
        │  telegram   │          │   linkedin   │
        │_formatter.py│          │_formatter.py │
        └─────┬──────┘          └──────┬───────┘
              │                         │
        ┌─────▼──────┐          ┌──────▼───────┐
        │  telegram   │          │   linkedin   │
        │_publisher.py│          │_publisher.py │
        └─────┬──────┘          └──────┬───────┘
              │                         │
              └────────────┼────────────┘
                           │
                    ┌──────▼──────┐
                    │   db.py     │
                    │(save results│
                    └─────────────┘
```

## Error handling strategy

| Error type | Handling |
|-----------|----------|
| Source unreachable | Log warning, skip source, continue with others |
| RSS parse failure | Fall back to HTML scraping |
| Claude API rate limit | Retry with exponential backoff (max 3 attempts) |
| Claude API error | Log error, skip article, continue |
| Post too long/short | Re-generate with adjusted prompt |
| Telegram API error | Log error, continue to LinkedIn |
| LinkedIn API error | Log error, record failure |
| Database error | Fatal — stop pipeline, alert via log |

## Scaling considerations (v2)

- **More sources**: Implement new parser class, add to registry
- **More platforms**: Implement new publisher class, add MCP server config
- **More languages**: Add language parameter to generator prompts
- **Higher frequency**: Move from GitHub Actions to a dedicated scheduler (Temporal, Airflow)
- **Content review**: Add a web UI with approval queue before publishing
