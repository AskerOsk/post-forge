# PostForge — Requirements

## Vision

Build an automated content pipeline that monitors AI company blogs (Anthropic, OpenAI, Google/DeepMind), generates platform-adapted posts using Claude, and publishes them to Telegram and LinkedIn. The system runs autonomously via GitHub Actions cron, with a human-in-the-loop dry-run mode for content review.

## Target users

- AI/ML enthusiasts who want to follow industry news
- Tech professionals who curate AI content for their audience
- Content creators who want to automate cross-platform publishing

## Functional requirements

### FR-1: Source monitoring
- Monitor RSS feeds and blog pages for Anthropic, OpenAI, and Google/DeepMind
- Detect new articles within 1 hour of publication (when running on schedule)
- Extract: title, URL, publication date, full text content, author, tags/categories
- Handle different page structures gracefully (each blog has unique HTML)
- Fallback to web scraping when RSS is unavailable or incomplete

### FR-2: Content generation
- Generate Telegram-style posts: concise (500-800 chars), emoji-rich, casual tone, Russian language
- Generate LinkedIn-style posts: professional (1200-1500 chars), structured, English language, with hashtags
- Include proper attribution: source name, link to original article
- Never copy original text verbatim — always create original summaries
- Support dry-run mode: generate posts and display them without publishing
- Each post must include: headline hook, key takeaways (2-3 points), call-to-action, source link

### FR-3: Publishing
- Publish to Telegram channel via Bot API (through MCP server)
- Publish to LinkedIn profile via LinkedIn API (through MCP server)
- Support scheduling: immediate publish or delayed publish
- Handle API rate limits and quota errors gracefully
- Retry failed publishes with exponential backoff (max 3 retries)

### FR-4: Deduplication
- Track all published articles in a local database
- Never publish the same article twice (match by URL + title hash)
- Provide a history endpoint: list last N published articles with metadata

### FR-5: Configuration
- All secrets via environment variables (.env file)
- Configurable: posting schedule, language, tone, max post length per platform
- Configurable: which sources to monitor (enable/disable per source)
- Configurable: content generation prompts (customizable system prompts)

## Non-functional requirements

### NFR-1: Reliability
- Pipeline must be idempotent — safe to re-run without side effects
- Partial failures (one platform down) must not block other platforms
- All errors logged with full context for debugging

### NFR-2: Performance
- Full pipeline run (check all sources + generate + publish) completes in under 5 minutes
- Minimize API costs: use Claude Sonnet for generation (not Opus)

### NFR-3: Observability
- Structured JSON logging via structlog
- Log every pipeline stage: fetch → parse → generate → publish
- Log API call durations, token usage, success/failure counts

### NFR-4: Security
- No secrets in code or git history
- .env.example with placeholder values only
- MCP server tokens never logged

### NFR-5: Portability
- Runs locally with `uv run`
- Runs in Docker with `docker compose up`
- Runs in GitHub Actions with cron trigger
- No platform-specific dependencies (Linux, macOS, Windows)

## Technical constraints

- Python 3.12+ (for modern asyncio features and type syntax)
- Claude Agent SDK for orchestration
- MCP protocol for external integrations
- SQLite for persistence (no external DB required)
- GitHub Actions for scheduling (free tier sufficient)

## Data models

### Article
```
- id: str (UUID)
- source: str (anthropic | openai | google)
- title: str
- url: str
- content: str (full text)
- author: str | None
- published_at: datetime
- tags: list[str]
- fetched_at: datetime
```

### GeneratedPost
```
- id: str (UUID)
- article_id: str (FK -> Article)
- platform: str (telegram | linkedin)
- content: str (formatted post text)
- language: str (ru | en)
- generated_at: datetime
- token_usage: int
```

### PublishResult
```
- id: str (UUID)
- post_id: str (FK -> GeneratedPost)
- platform: str
- status: str (success | failed | skipped)
- platform_post_id: str | None
- published_at: datetime | None
- error_message: str | None
```

## Pipeline flow

```
[Cron trigger / Manual run]
        │
        ▼
[Fetch new articles from all sources]
        │
        ▼
[Deduplicate against DB]
        │
        ▼
[For each new article:]
  ├─► [Generate Telegram post (RU)]
  │         │
  │         ▼
  │   [Publish to Telegram via MCP]
  │
  └─► [Generate LinkedIn post (EN)]
            │
            ▼
      [Publish to LinkedIn via MCP]
        │
        ▼
[Log results + update DB]
```

## Out of scope (v1)

- Web dashboard for content review
- Multi-language support beyond RU/EN
- Twitter/X publishing
- Image generation for posts
- Content scheduling queue
- Analytics and engagement tracking
- User authentication or multi-tenant support
