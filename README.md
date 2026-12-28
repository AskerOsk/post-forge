# ⚡ PostForge

> Forge AI news into ready-to-publish posts — automatically. Monitors tech blogs, generates platform-adapted content with Claude, and publishes to Telegram & LinkedIn.

Built with the **Anthropic Python SDK**, `asyncio`, and modern Python tooling.

## Architecture

```
┌───────────┐   ┌───────────┐   ┌─────────────────┐
│ Anthropic │   │  OpenAI   │   │ Google DeepMind │
│   blog    │   │   blog    │   │      blog       │
└─────┬─────┘   └─────┬─────┘   └────────┬────────┘
      └───────────────┼──────────────────┘
                      │  RSS, HTML scraping as fallback
                      ▼
        ┌───────────────────────────┐
        │  Deduplication (SQLite)   │
        └─────────────┬─────────────┘
                      ▼
        ┌───────────────────────────┐
        │     Curation (Claude)     │
        │ both / Telegram / skip    │
        └─────────────┬─────────────┘
                      ▼
        ┌───────────────────────────┐
        │    Generation (Claude)    │
        │ Telegram RU │ LinkedIn EN │
        └──────┬─────────────┬──────┘
               ▼             ▼
       ┌──────────────┐ ┌──────────────┐
       │ Telegram     │ │ LinkedIn     │
       │ Bot API      │ │ API          │
       └──────────────┘ └──────────────┘
```

`src/agent.py` runs these steps in order. It is a plain `asyncio` pipeline: Claude decides
what to publish and writes the posts, while the control flow stays in regular Python code.

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Orchestration | Python `asyncio` |
| AI Model | Claude Sonnet 4.6 via the Anthropic Python SDK |
| Publishing | Telegram Bot API + LinkedIn API (`httpx`) |
| Article Sources | RSS (`feedparser`), BeautifulSoup as fallback |
| Database | SQLite (aiosqlite) |
| Package Manager | uv |
| Testing | pytest + pytest-asyncio |
| Linting | ruff |
| Container | Docker + Docker Compose |

## Quick Start

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager
- Anthropic API key
- Telegram Bot Token (from @BotFather)
- LinkedIn OAuth credentials

### Installation

```bash
# Clone the repository
git clone https://github.com/AskerOsk/post-forge.git
cd post-forge

# Install dependencies (including dev tools)
uv sync --extra dev

# Copy environment template
cp .env.example .env

# Edit .env with your credentials
```

### Configuration

Edit `.env` with your API keys:

```env
ANTHROPIC_API_KEY=sk-ant-...
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
TELEGRAM_CHANNEL_ID=-100123456789
LINKEDIN_ACCESS_TOKEN=AQV...
LINKEDIN_PERSON_ID=...
```

`LINKEDIN_PERSON_ID` is the bare ID: the code adds the `urn:li:person:` prefix.

### Usage

```bash
# Run the pipeline without publishing (dry run, still calls the Claude API)
uv run python -m src.main --dry-run

# Run full pipeline
uv run python -m src.main

# Run with Docker
docker compose run --rm app --dry-run
docker compose up
```

## Development

```bash
# Run tests
uv run pytest

# Run linter
uv run ruff check src/ tests/

# Format code
uv run ruff format src/ tests/
```

### Built with Claude Code

This project was developed with Claude Code and the following plugins:

```bash
# Architecture & planning
/plugin marketplace add piercelamb/deep-project
/plugin install deep-project
/plugin install deep-plan
/plugin install deep-implement

# Code review
/plugin install code-review

# Run the workflow
/deep-project @planning/requirements.md
/deep-plan @planning/02-parsers/spec.md
/code-review
```

## Project Structure

```
post-forge/
├── pyproject.toml             # Dependencies & project config
├── Dockerfile
├── docker-compose.yml
├── ci.yml                     # CI workflow template (not active)
├── pipeline.yml               # Scheduled run template (not active)
├── architecture.md            # Original design notes
├── prompts.md                 # Prompt design notes
├── planning/                  # Requirements and per-module specs
├── src/
│   ├── main.py                # CLI entrypoint
│   ├── agent.py               # Pipeline orchestration
│   ├── config.py              # Pydantic Settings
│   ├── exceptions.py          # Custom exceptions
│   ├── logging.py             # structlog setup
│   ├── parsers/               # One parser per blog
│   ├── generator/             # Curation, prompts, post generation
│   ├── publishers/            # Telegram and LinkedIn clients
│   └── storage/               # SQLite and data models
└── tests/                     # Mirrors src/
```

## How It Works

1. **Fetch** — Parsers read each blog's RSS feed and fall back to HTML scraping
2. **Deduplicate** — Already published articles are filtered out using the SQLite database
3. **Curate** — Claude decides whether an article goes to both platforms, to Telegram only, or is skipped
4. **Generate** — Claude writes a post per platform from the article title and summary (Telegram in Russian, LinkedIn in English)
5. **Publish** — Posts are sent through the Telegram Bot API and the LinkedIn API, with retries
6. **Record** — Successful publications are saved to the database

A failure in one source or platform is logged and does not stop the others.

## Current Limitations

- **No scheduled runs yet.** `ci.yml` and `pipeline.yml` are templates outside `.github/workflows/`, so GitHub Actions does not run them.
- **MCP is not used.** The original design planned MCP servers and the Claude Agent SDK; publishing currently calls the platform APIs directly.

## Examples

Illustrative examples of the target format, not real output.

### Telegram Post (Russian)
> 🔬 **Anthropic выпустили Claude 4.6 Opus**
>
> Новая модель показывает значительный прогресс в агентных задачах и длинных рассуждениях. Ключевые улучшения:
>
> → Улучшенное следование инструкциям
> → Более глубокое планирование в многошаговых задачах
> → Поддержка extended thinking
>
> 📎 Подробнее: anthropic.com/news/...

### LinkedIn Post (English)
> Anthropic just released Claude 4.6 Opus — and it's a significant leap forward.
>
> Here's what caught my attention:
>
> The model shows remarkable improvement in agentic workflows...
>
> #AI #Anthropic #Claude #MachineLearning

## License

MIT

## Contributing

Contributions are welcome. Please make sure the tests and the linter pass before submitting a PR.
