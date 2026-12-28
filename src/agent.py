"""Main orchestration agent for the PostForge pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field

import structlog

from src.config import Settings
from src.exceptions import GeneratorError, ParserError, PublisherError
from src.generator.curator import ArticleCurator
from src.generator.linkedin import LinkedInFormatter
from src.generator.telegram import TelegramFormatter
from src.parsers.anthropic import AnthropicParser
from src.parsers.base import BaseParser
from src.parsers.google import GoogleParser
from src.parsers.openai import OpenAIParser
from src.publishers.linkedin import LinkedInPublisher
from src.publishers.telegram import TelegramPublisher
from src.storage.db import Database
from src.storage.models import Article

logger = structlog.get_logger()


@dataclass
class PipelineResult:
    """Summary of a pipeline run."""

    articles_found: int = 0
    articles_new: int = 0
    articles_approved: int = 0
    telegram_published: int = 0
    linkedin_published: int = 0
    errors: list[str] = field(default_factory=list)


class PostForgeAgent:
    """Orchestrates the full parse → curate → generate → publish pipeline."""

    def __init__(self, settings: Settings, dry_run: bool = False) -> None:
        self._settings = settings
        self._dry_run = dry_run
        self._db = Database(settings.database_url)
        self._curator = ArticleCurator(api_key=settings.anthropic_api_key)
        self._telegram_gen = TelegramFormatter(api_key=settings.anthropic_api_key)
        self._linkedin_gen = LinkedInFormatter(api_key=settings.anthropic_api_key)
        self._telegram_pub = TelegramPublisher(
            bot_token=settings.telegram_bot_token,
            channel_id=settings.telegram_channel_id,
            dry_run=dry_run,
        )
        self._linkedin_pub = LinkedInPublisher(
            access_token=settings.linkedin_access_token,
            person_id=settings.linkedin_person_id,
            dry_run=dry_run,
        )
        self._parsers: list[BaseParser] = [
            AnthropicParser(),
            OpenAIParser(),
            GoogleParser(),
        ]

    async def initialize(self) -> None:
        """Initialize database and connections."""
        await self._db.initialize()
        logger.info("agent_initialized", dry_run=self._dry_run)

    async def run(self) -> PipelineResult:
        """Execute the full pipeline."""
        result = PipelineResult()

        # 1. Fetch articles from all sources
        all_articles: list[Article] = []
        for parser in self._parsers:
            try:
                articles = await parser.fetch_articles()
                all_articles.extend(articles)
                logger.info(
                    "parser_complete",
                    source=parser.source_name,
                    count=len(articles),
                )
            except ParserError as exc:
                error_msg = f"Parser {parser.source_name} failed: {exc}"
                logger.error("parser_failed", source=parser.source_name, error=str(exc))
                result.errors.append(error_msg)

        result.articles_found = len(all_articles)

        # 2. Filter out already-published articles
        new_articles: list[Article] = []
        for article in all_articles:
            if not await self._db.is_published(article.url):
                new_articles.append(article)

        result.articles_new = len(new_articles)
        logger.info(
            "dedup_complete",
            total=result.articles_found,
            new=result.articles_new,
        )

        # 3. Process each new article
        for article in new_articles:
            await self._process_article(article, result)

        logger.info(
            "pipeline_complete",
            articles_found=result.articles_found,
            articles_new=result.articles_new,
            articles_approved=result.articles_approved,
            telegram_published=result.telegram_published,
            linkedin_published=result.linkedin_published,
            errors=len(result.errors),
        )
        return result

    async def _process_article(
        self, article: Article, result: PipelineResult
    ) -> None:
        """Curate, generate, and publish for a single article."""
        # Curate
        try:
            decision = await self._curator.evaluate(article)
        except GeneratorError as exc:
            result.errors.append(f"Curation failed for {article.url}: {exc}")
            return

        if not decision.should_publish_telegram and not decision.should_publish_linkedin:
            logger.info("article_skipped", url=article.url, reason=decision.reason)
            return

        result.articles_approved += 1

        # Generate and publish to Telegram
        if decision.should_publish_telegram:
            await self._publish_telegram(article, result)

        # Generate and publish to LinkedIn
        if decision.should_publish_linkedin:
            await self._publish_linkedin(article, result)

    async def _publish_telegram(
        self, article: Article, result: PipelineResult
    ) -> None:
        """Generate and publish a Telegram post."""
        try:
            post = await self._telegram_gen.generate(article)
            pub_result = await self._telegram_pub.publish_with_retry(post.text)
            if pub_result.success:
                if not self._dry_run:
                    await self._db.mark_published(article.url, "telegram", pub_result)
                result.telegram_published += 1
            else:
                result.errors.append(
                    f"Telegram publish failed for {article.url}: {pub_result.error}"
                )
        except (GeneratorError, PublisherError) as exc:
            result.errors.append(f"Telegram pipeline failed for {article.url}: {exc}")
            logger.error("telegram_failed", url=article.url, error=str(exc))

    async def _publish_linkedin(
        self, article: Article, result: PipelineResult
    ) -> None:
        """Generate and publish a LinkedIn post."""
        try:
            post = await self._linkedin_gen.generate(article)
            pub_result = await self._linkedin_pub.publish_with_retry(post.text)
            if pub_result.success:
                if not self._dry_run:
                    await self._db.mark_published(article.url, "linkedin", pub_result)
                result.linkedin_published += 1
            else:
                result.errors.append(
                    f"LinkedIn publish failed for {article.url}: {pub_result.error}"
                )
        except (GeneratorError, PublisherError) as exc:
            result.errors.append(f"LinkedIn pipeline failed for {article.url}: {exc}")
            logger.error("linkedin_failed", url=article.url, error=str(exc))

    async def close(self) -> None:
        """Clean up all resources."""
        await self._db.close()
        for parser in self._parsers:
            await parser.close()
        await self._telegram_pub.close()
        await self._linkedin_pub.close()
        logger.info("agent_closed")
