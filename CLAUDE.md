# PostForge — Project Rules

## Project overview

PostForge — автоматизированная система, которая мониторит блоги Anthropic, OpenAI и Google/DeepMind, генерирует адаптированные посты с помощью Claude, и публикует их в Telegram-канал и LinkedIn. Проект — асинхронный конвейер на Python: Claude вызывается через Anthropic SDK, публикация идёт напрямую через API платформ.

## Tech stack

- **Language**: Python 3.12+
- **Package manager**: uv (NOT pip, NOT poetry)
- **LLM client**: Anthropic Python SDK (`anthropic`)
- **AI model**: Claude Sonnet 4.6 (`claude-sonnet-4-6`) для отбора статей и генерации постов
- **Sources**: RSS (`feedparser`), при сбое — HTML (`beautifulsoup4`)
- **Publishing**: Telegram Bot API и LinkedIn API через `httpx`
- **Database**: SQLite (через `aiosqlite`) для дедупликации и истории
- **Scheduler**: пока нет; `pipeline.yml` и `ci.yml` — шаблоны вне `.github/workflows/`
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
├── generator/        # Отбор статей и генерация постов через Claude API
│   ├── curator.py    # ArticleCurator: Article -> CurationDecision
│   ├── prompts.py    # Системные промпты для каждой платформы
│   ├── telegram.py   # TelegramFormatter: Article -> TelegramPost
│   └── linkedin.py   # LinkedInFormatter: Article -> LinkedInPost
├── publishers/       # Публикация через API платформ
│   ├── base.py       # ABC: publish(post) -> PublishResult
│   ├── telegram.py   # Telegram Bot API
│   └── linkedin.py   # LinkedIn API
├── storage/          # Персистентность
│   ├── models.py     # Dataclasses: Article, TelegramPost, LinkedInPost, PublishResult
│   └── db.py         # SQLite: is_published(), mark_published(), get_history()
├── agent.py          # Оркестрация конвейера (asyncio)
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
LINKEDIN_PERSON_ID=        # ID автора без префикса urn:li:person:
DATABASE_URL=sqlite:///data/pipeline.db
LOG_LEVEL=INFO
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
