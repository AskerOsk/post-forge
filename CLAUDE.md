# PostForge — Project Rules

## Project overview

PostForge — автоматизированная система, которая мониторит блоги Anthropic, OpenAI и Google/DeepMind, генерирует адаптированные посты с помощью Claude, и публикует их в Telegram-канал и LinkedIn. Проект построен на Claude Agent SDK (Python) и MCP-серверах.

## Tech stack

- **Language**: Python 3.12+
- **Package manager**: uv (NOT pip, NOT poetry)
- **Core framework**: Claude Agent SDK (`claude-agent-sdk`)
- **AI model**: Claude Sonnet 4.6 для генерации постов (cost-effective), Claude Opus 4.6 для сложных задач
- **MCP servers**:
  - `@iqai/mcp-telegram` — публикация в Telegram
  - `linkedin-mcpserver` — публикация в LinkedIn
  - MCP Fetch — парсинг веб-страниц
- **Database**: SQLite (через `aiosqlite`) для дедупликации и истории
- **Scheduler**: GitHub Actions (cron) для production, APScheduler для local dev
- **Testing**: pytest + pytest-asyncio
- **Linting**: ruff
- **Type checking**: pyright
- **Containerization**: Docker + docker-compose

## Architecture

```
src/
├── parsers/          # Один парсер на источник, все наследуют BaseParser
│   ├── base.py       # ABC: fetch_articles() -> list[Article]
│   ├── anthropic.py
│   ├── openai.py
│   └── google.py
├── generator/        # Генерация постов через Claude API
│   ├── prompts.py    # Системные промпты для каждой платформы
│   ├── telegram.py   # TelegramFormatter: Article -> TelegramPost
│   └── linkedin.py   # LinkedInFormatter: Article -> LinkedInPost
├── publishers/       # MCP-интеграции для публикации
│   ├── base.py       # ABC: publish(post) -> PublishResult
│   ├── telegram.py   # Через MCP Telegram server
│   └── linkedin.py   # Через MCP LinkedIn server
├── storage/          # Персистентность
│   ├── models.py     # Dataclasses: Article, TelegramPost, LinkedInPost, PublishResult
│   └── db.py         # SQLite: is_published(), mark_published(), get_history()
├── agent.py          # Главный агент на Claude Agent SDK
├── config.py         # Pydantic Settings из .env
└── main.py           # Entrypoint
```

## Code conventions

### General
- Весь код на английском (имена переменных, функций, классов, комментарии)
- Docstrings на английском в Google style
- Type hints обязательны везде
- Никаких `Any` типов без явного обоснования
- Максимальная длина строки: 100 символов
- Используй `pathlib.Path` вместо `os.path`
- Используй `httpx` вместо `requests` (async-first)
- Используй `asyncio` и `async/await` везде где возможно

### Error handling
- Всегда обрабатывай ошибки API (rate limits, timeouts, auth failures)
- Используй custom exceptions в `src/exceptions.py`
- Логируй через `structlog` с JSON-форматированием
- Никогда не используй bare `except:` — всегда конкретные типы

### Naming
- Functions: `snake_case` — `fetch_articles`, `generate_post`
- Classes: `PascalCase` — `AnthropicParser`, `TelegramPublisher`
- Constants: `UPPER_SNAKE_CASE` — `MAX_RETRY_COUNT`
- Private methods: `_prefixed` — `_parse_html`
- Modules: `snake_case` — `telegram.py`

### Testing
- Каждый модуль имеет тесты в `tests/` с зеркальной структурой
- Тесты именуются `test_{module}.py`
- Используй fixtures для mock-данных
- Обязательно тестируй edge cases: пустой ответ API, невалидный HTML, дубликаты
- Минимальное покрытие: 80%

### Git
- Conventional commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `ci:`
- Одна фича = одна ветка = один PR
- Squash merge в main
- Не коммить `.env`, API ключи, session files

### Dependencies
- Добавляй зависимости через `uv add <package>`
- Минимизируй количество зависимостей
- Предпочитай стандартную библиотеку Python где возможно

## Environment variables

Все секреты хранятся в `.env` (никогда не коммитить):

```
ANTHROPIC_API_KEY=         # Claude API
TELEGRAM_BOT_TOKEN=        # от @BotFather
TELEGRAM_CHANNEL_ID=       # ID канала для публикации
LINKEDIN_ACCESS_TOKEN=     # OAuth 2.0 token
LINKEDIN_PERSON_ID=        # URN автора
DATABASE_URL=sqlite:///data/pipeline.db
LOG_LEVEL=INFO
```

## MCP Server configuration

```json
{
  "mcpServers": {
    "telegram": {
      "command": "npx",
      "args": ["-y", "@iqai/mcp-telegram"],
      "env": {
        "TELEGRAM_BOT_TOKEN": "${TELEGRAM_BOT_TOKEN}"
      }
    },
    "fetch": {
      "command": "npx",
      "args": ["-y", "@anthropic/mcp-fetch"]
    }
  }
}
```

## Commands

```bash
# Development
uv run python -m src.main              # Run pipeline once
uv run python -m src.main --dry-run    # Preview without publishing
uv run pytest                          # Run tests
uv run ruff check src/ tests/          # Lint
uv run pyright src/                    # Type check

# Docker
docker compose up                      # Run full pipeline
docker compose run app --dry-run       # Preview mode
```

## Important notes

- Парсеры должны быть идемпотентны — повторный запуск не создаёт дубликатов
- Генератор НЕ копирует текст статей — он создаёт оригинальный контент с attribution
- LinkedIn посты должны быть 1200-1500 символов, Telegram — 500-800 символов
- Все внешние API вызовы имеют retry с exponential backoff
- При ошибке публикации на одну платформу — продолжаем на другую
