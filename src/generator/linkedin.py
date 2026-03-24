"""LinkedIn post generation via Claude API."""

from __future__ import annotations

import anthropic
import structlog

from src.exceptions import GeneratorError
from src.generator.prompts import LINKEDIN_SYSTEM_PROMPT
from src.storage.models import Article, LinkedInPost

logger = structlog.get_logger()

MAX_RETRIES = 3
MODEL = "claude-sonnet-4-6-20250514"


class LinkedInFormatter:
    """Generate LinkedIn posts from articles using Claude."""

    def __init__(self, api_key: str) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def generate(self, article: Article) -> LinkedInPost:
        """Generate a LinkedIn post for the given article."""
        prompt = LINKEDIN_SYSTEM_PROMPT.format(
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
                    max_tokens=2048,
                    messages=[{"role": "user", "content": prompt}],
                )
                text = response.content[0].text  # type: ignore[union-attr]

                return LinkedInPost(text=text, article_url=article.url)
            except (ValueError, KeyError, IndexError) as exc:
                last_error = exc
                logger.warning(
                    "linkedin_generation_retry",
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
            f"Failed to generate valid LinkedIn post after {MAX_RETRIES} "
            f"attempts: {last_error}"
        )
