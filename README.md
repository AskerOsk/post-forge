# ⚡ PostForge

> Forge AI news into ready-to-publish posts — automatically. Monitors tech blogs, generates platform-adapted content with Claude, and publishes to Telegram & LinkedIn.

Built with **Claude Agent SDK**, **MCP servers**, and modern Python tooling.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    GitHub Actions (cron)                 │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│              Claude Agent SDK (Python)                   │
│                  Orchestration layer                     │
└────┬───────────────────┼───────────────────────┬────────┘
     │                   │                       │
     ▼                   ▼                       ▼
┌──────────┐    ┌────────────────┐    ┌──────────────────┐
│ Anthropic│    │    OpenAI      │    │  Google/DeepMind │
│   Blog   │    │     Blog       │    │      Blog        │
└──────────┘    └────────────────┘    └──────────────────┘
     │                   │                       │
     └───────────┬───────┴───────────────────────┘
                 │  MCP Fetch Server
                 ▼
┌─────────────────────────────────────────────────────────┐
│                Content Generation (Claude)               │
│         Telegram (RU, casual) │ LinkedIn (EN, pro)       │
└────────────────┬──────────────┬──────────────────────────┘
                 │              │
                 ▼              ▼
        ┌──────────────┐  ┌──────────────┐
        │MCP Telegram  │  │MCP LinkedIn  │
        │   Server     │  │   Server     │
        └──────┬───────┘  └──────┬───────┘
               │                 │
               ▼                 ▼
        ┌──────────────┐  ┌──────────────┐
        │   Telegram   │  │   LinkedIn   │
        │   Channel    │  │   Profile    │
        └──────────────┘  └──────────────┘
```

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Orchestration | Claude Agent SDK (Python) |
| AI Model | Claude Sonnet 4.6 |
| Publishing | MCP Telegram + MCP LinkedIn servers |
| Web Scraping | MCP Fetch server + BeautifulSoup |
| Database | SQLite (aiosqlite) |
| Scheduling | GitHub Actions cron |
| Package Manager | uv |
| Testing | pytest + pytest-asyncio |
| Linting | ruff + pyright |
| Container | Docker + docker-compose |
| CI/CD | GitHub Actions |

## Quick Start

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager
- Node.js 18+ (for MCP servers)
- Anthropic API key
- Telegram Bot Token (from @BotFather)
- LinkedIn OAuth credentials

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/postforge.git
cd postforge

# Install dependencies
uv sync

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
LINKEDIN_PERSON_ID=urn:li:person:...
```

### Usage

```bash
# Preview posts without publishing (dry run)
uv run python -m src.main --dry-run

# Run full pipeline
uv run python -m src.main

# Run with Docker
docker compose up
```

## Development

```bash
# Run tests
uv run pytest

# Run linter
uv run ruff check src/ tests/

# Type checking
uv run pyright src/

# Format code
uv run ruff format src/ tests/
```

### Claude Code Plugins (recommended)

This project was built using Claude Code with the following plugins for maximum code quality:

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
/deep-plan @planning/01-parsers/spec.md
/deep-implement @planning/sections/
/code-review
```

## Project Structure

```
postforge/
├── CLAUDE.md                  # Claude Code configuration
├── README.md                  # This file
├── .env.example               # Environment template
├── pyproject.toml             # Dependencies & project config
├── Dockerfile                 # Container definition
├── docker-compose.yml         # Docker orchestration
├── .github/
│   └── workflows/
│       ├── ci.yml             # Tests + linting on PR
│       └── pipeline.yml       # Scheduled pipeline run
├── planning/
│   └── requirements.md        # Project requirements
├── src/
│   ├── __init__.py
│   ├── main.py                # Entrypoint
│   ├── agent.py               # Claude Agent SDK orchestration
│   ├── config.py              # Pydantic Settings
│   ├── exceptions.py          # Custom exceptions
│   ├── parsers/               # Blog parsers
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── anthropic.py
│   │   ├── openai.py
│   │   └── google.py
│   ├── generator/             # Content generation
│   │   ├── __init__.py
│   │   ├── prompts.py
│   │   ├── telegram.py
│   │   └── linkedin.py
│   ├── publishers/            # Platform publishing
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── telegram.py
│   │   └── linkedin.py
│   └── storage/               # Persistence
│       ├── __init__.py
│       ├── models.py
│       └── db.py
├── tests/
│   ├── conftest.py
│   ├── test_parsers/
│   ├── test_generator/
│   ├── test_publishers/
│   └── test_storage/
└── docs/
    ├── architecture.md
    └── prompts.md
```

## How It Works

1. **Fetch** — Parsers check each blog for new articles via RSS/scraping
2. **Deduplicate** — New articles are checked against the SQLite database
3. **Generate** — Claude creates platform-specific posts (Telegram in Russian, LinkedIn in English)
4. **Publish** — MCP servers handle API calls to each platform
5. **Log** — Results are stored in the database with full metadata

## Examples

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

Contributions are welcome! Please read the contributing guidelines and ensure your code passes all checks before submitting a PR.
