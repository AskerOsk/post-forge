"""Telegram post generation via Claude API."""

from __future__ import annotations

import anthropic
import structlog

from src.exceptions import GeneratorError
from src.generator.prompts import TELEGRAM_SYSTEM_PROMPT
from src.storage.models import Article, TelegramPost

logger = structlog.get_logger()

MAX_RETRIES = 3
MODEL = "claude-sonnet-4-6-20250514"


class TelegramFormatter:
    """Generate Telegram posts from articles using Claude."""

    def __init__(self, api_key: str) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def generate(self, article: Article) -> TelegramPost:
        """Generate a Telegram post for the given article."""
        prompt = TELEGRAM_SYSTEM_PROMPT.format(
            emoji="",
            title=article.title,
            source_name=article.source,
            url=article.url,
            published_at=article.published_date or "N/A",
            author=article.author or "N/A",
            content=article.content_summary,
        )

        last_error: Exception | None = None
        for attempt in range(MAX_RETRIES):
            try:
                response = await self._client.messages.create(
                    model=MODEL,
                    max_tokens=1024,
                    messages=[{"role": "user", "content": prompt}],
                )
                text = response.content[0].text  # type: ignore[union-attr]

                return TelegramPost(text=text, article_url=article.url)
            except (ValueError, KeyError, IndexError) as exc:
                last_error = exc
                logger.warning(
                    "telegram_generation_retry",
                    attempt=attempt,
                    error=str(exc),
                )
                continue
            except anthropic.RateLimitError as exc:
                raise GeneratorError(
                    f"Rate limited by Claude API: {exc}"
                ) from exc
            except anthropic.APIError as exc:
                raise GeneratorError(
                    f"Claude API error: {exc}"
                ) from exc

        raise GeneratorError(
            f"Failed to generate valid Telegram post after {MAX_RETRIES} "
            f"attempts: {last_error}"
        )
