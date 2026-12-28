"""Tests for the main orchestration agent."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from src.agent import PipelineResult, PostForgeAgent
from src.config import Settings
from src.exceptions import GeneratorError, ParserError
from src.generator.curator import CurationDecision
from src.storage.models import Article, PublishResult


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        anthropic_api_key="test-key",
        telegram_bot_token="tg-token",
        telegram_channel_id="@test",
        linkedin_access_token="li-token",
        linkedin_person_id="person123",
        database_url=f"sqlite:///{tmp_path}/test.db",
        log_level="DEBUG",
    )


def _make_article(url: str = "https://example.com/article") -> Article:
    return Article(
        url=url,
        title="Test Article",
        source="Anthropic",
        content_summary="A test summary.",
    )


class TestPipelineResult:
    def test_defaults(self) -> None:
        r = PipelineResult()
        assert r.articles_found == 0
        assert r.errors == []


class TestPostForgeAgent:
    async def test_full_pipeline_dry_run(self, tmp_path: Path) -> None:
        settings = _make_settings(tmp_path)
        agent = PostForgeAgent(settings=settings, dry_run=True)
        await agent.initialize()

        article = _make_article()

        # Mock parsers to return one article
        for parser in agent._parsers:
            parser.fetch_articles = AsyncMock(return_value=[article])

        # Mock curator to approve
        agent._curator.evaluate = AsyncMock(
            return_value=CurationDecision(
                decision="publish_both", reason="Important"
            )
        )

        # Mock generators to return valid posts
        mock_tg_post = MagicMock()
        mock_tg_post.text = "x" * 600
        mock_tg_post.article_url = article.url
        agent._telegram_gen.generate = AsyncMock(return_value=mock_tg_post)

        mock_li_post = MagicMock()
        mock_li_post.text = "x" * 1300
        mock_li_post.article_url = article.url
        agent._linkedin_gen.generate = AsyncMock(return_value=mock_li_post)

        result = await agent.run()

        assert result.articles_found == 3  # 3 parsers, same article
        assert result.articles_approved >= 1
        assert result.telegram_published >= 1
        assert result.linkedin_published >= 1
        assert result.errors == []

        await agent.close()

    async def test_dry_run_does_not_mark_published(
        self, tmp_path: Path
    ) -> None:
        settings = _make_settings(tmp_path)
        agent = PostForgeAgent(settings=settings, dry_run=True)
        await agent.initialize()

        article = _make_article()
        for parser in agent._parsers:
            parser.fetch_articles = AsyncMock(return_value=[])
        agent._parsers[0].fetch_articles = AsyncMock(return_value=[article])
        agent._curator.evaluate = AsyncMock(
            return_value=CurationDecision(
                decision="publish_both", reason="Important"
            )
        )
        agent._telegram_gen.generate = AsyncMock(
            return_value=MagicMock(text="x" * 600)
        )
        agent._linkedin_gen.generate = AsyncMock(
            return_value=MagicMock(text="x" * 1300)
        )

        result = await agent.run()

        assert result.telegram_published == 1
        assert result.linkedin_published == 1
        assert not await agent._db.is_published(article.url)

        await agent.close()

    async def test_real_run_marks_published(self, tmp_path: Path) -> None:
        settings = _make_settings(tmp_path)
        agent = PostForgeAgent(settings=settings, dry_run=False)
        await agent.initialize()

        article = _make_article()
        for parser in agent._parsers:
            parser.fetch_articles = AsyncMock(return_value=[])
        agent._parsers[0].fetch_articles = AsyncMock(return_value=[article])
        agent._curator.evaluate = AsyncMock(
            return_value=CurationDecision(
                decision="publish_both", reason="Important"
            )
        )
        agent._telegram_gen.generate = AsyncMock(
            return_value=MagicMock(text="x" * 600)
        )
        agent._linkedin_gen.generate = AsyncMock(
            return_value=MagicMock(text="x" * 1300)
        )
        agent._telegram_pub.publish = AsyncMock(
            return_value=PublishResult(platform="telegram", success=True)
        )
        agent._linkedin_pub.publish = AsyncMock(
            return_value=PublishResult(platform="linkedin", success=True)
        )

        await agent.run()

        assert await agent._db.is_published_to(article.url, "telegram")
        assert await agent._db.is_published_to(article.url, "linkedin")

        await agent.close()

    async def test_parser_failure_continues(self, tmp_path: Path) -> None:
        settings = _make_settings(tmp_path)
        agent = PostForgeAgent(settings=settings, dry_run=True)
        await agent.initialize()

        # First parser fails, others return empty
        agent._parsers[0].fetch_articles = AsyncMock(
            side_effect=ParserError("Network error")
        )
        agent._parsers[1].fetch_articles = AsyncMock(return_value=[])
        agent._parsers[2].fetch_articles = AsyncMock(return_value=[])

        result = await agent.run()

        assert result.articles_found == 0
        assert len(result.errors) == 1
        assert "Network error" in result.errors[0]

        await agent.close()

    async def test_skipped_article_not_published(
        self, tmp_path: Path
    ) -> None:
        settings = _make_settings(tmp_path)
        agent = PostForgeAgent(settings=settings, dry_run=True)
        await agent.initialize()

        article = _make_article()
        for parser in agent._parsers:
            parser.fetch_articles = AsyncMock(return_value=[])
        agent._parsers[0].fetch_articles = AsyncMock(return_value=[article])

        agent._curator.evaluate = AsyncMock(
            return_value=CurationDecision(decision="skip", reason="Not relevant")
        )

        result = await agent.run()

        assert result.articles_approved == 0
        assert result.telegram_published == 0
        assert result.linkedin_published == 0

        await agent.close()

    async def test_dedup_filters_published(self, tmp_path: Path) -> None:
        settings = _make_settings(tmp_path)
        agent = PostForgeAgent(settings=settings, dry_run=True)
        await agent.initialize()

        article = _make_article()

        # Pre-mark as published
        pub_result = PublishResult(platform="telegram", success=True)
        await agent._db.mark_published(article.url, "telegram", pub_result)

        for parser in agent._parsers:
            parser.fetch_articles = AsyncMock(return_value=[article])

        result = await agent.run()

        assert result.articles_found == 3
        assert result.articles_new == 0

        await agent.close()

    async def test_curation_error_skips_article(
        self, tmp_path: Path
    ) -> None:
        settings = _make_settings(tmp_path)
        agent = PostForgeAgent(settings=settings, dry_run=True)
        await agent.initialize()

        article = _make_article()
        for parser in agent._parsers:
            parser.fetch_articles = AsyncMock(return_value=[])
        agent._parsers[0].fetch_articles = AsyncMock(return_value=[article])

        agent._curator.evaluate = AsyncMock(
            side_effect=GeneratorError("API down")
        )

        result = await agent.run()

        assert result.articles_approved == 0
        assert len(result.errors) == 1
        assert "Curation failed" in result.errors[0]

        await agent.close()
