"""AI curation logic — decide which articles to publish."""

from __future__ import annotations

import json
from dataclasses import dataclass

import anthropic
import structlog

from src.exceptions import GeneratorError
from src.generator.prompts import CURATION_PROMPT
from src.storage.models import Article

logger = structlog.get_logger()

MODEL = "claude-sonnet-4-6-20250514"


@dataclass(frozen=True)
class CurationDecision:
    """Result of AI curation evaluation."""

    decision: str  # "publish_both", "publish_telegram_only", "skip"
    reason: str

    @property
    def should_publish_telegram(self) -> bool:
        return self.decision in ("publish_both", "publish_telegram_only")

    @property
    def should_publish_linkedin(self) -> bool:
        return self.decision == "publish_both"


class ArticleCurator:
    """Evaluate articles for publishing worthiness using Claude."""

    def __init__(self, api_key: str) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def evaluate(self, article: Article) -> CurationDecision:
        """Evaluate whether an article should be published."""
        prompt = CURATION_PROMPT.format(
            title=article.title,
            source_name=article.source,
            published_at=article.published_date or "N/A",
            content=article.content_summary,
        )

        try:
            response = await self._client.messages.create(
                model=MODEL,
                max_tokens=256,
                messages=[{"role": "user", "content": prompt}],
            )
            text = response.content[0].text  # type: ignore[union-attr]
            data = json.loads(text)

            decision = data.get("decision", "skip")
            reason = data.get("reason", "")

            if decision not in ("publish_both", "publish_telegram_only", "skip"):
                logger.warning(
                    "invalid_curation_decision",
                    decision=decision,
                    article=article.url,
                )
                decision = "skip"

            logger.info(
                "article_curated",
                url=article.url,
                decision=decision,
                reason=reason,
            )
            return CurationDecision(decision=decision, reason=reason)

        except json.JSONDecodeError as exc:
            logger.error("curation_json_parse_failed", error=str(exc))
            return CurationDecision(decision="skip", reason="Failed to parse response")
        except anthropic.APIError as exc:
            raise GeneratorError(f"Curation API error: {exc}") from exc
