"""Tests for data models."""

from datetime import datetime

import pytest

from src.storage.models import Article, LinkedInPost, PublishResult, TelegramPost


class TestArticle:
    def test_valid_article(self) -> None:
        article = Article(
            url="https://anthropic.com/news/test",
            title="Test Article",
            source="Anthropic",
            content_summary="A test summary.",
        )
        assert article.url == "https://anthropic.com/news/test"
        assert article.source == "Anthropic"
        assert article.published_date is None
        assert article.author is None

    def test_article_with_all_fields(self) -> None:
        dt = datetime(2026, 3, 24)
        article = Article(
            url="https://openai.com/blog/test",
            title="Test",
            source="OpenAI",
            content_summary="Summary",
            published_date=dt,
            author="Sam Altman",
        )
        assert article.published_date == dt
        assert article.author == "Sam Altman"

    def test_empty_url_raises(self) -> None:
        with pytest.raises(ValueError, match="url must not be empty"):
            Article(url="", title="T", source="S", content_summary="C")

    def test_empty_title_raises(self) -> None:
        with pytest.raises(ValueError, match="title must not be empty"):
            Article(url="http://x", title="", source="S", content_summary="C")

    def test_empty_source_raises(self) -> None:
        with pytest.raises(ValueError, match="source must not be empty"):
            Article(url="http://x", title="T", source="", content_summary="C")

    def test_frozen(self) -> None:
        article = Article(url="http://x", title="T", source="S", content_summary="C")
        with pytest.raises(AttributeError):
            article.title = "changed"  # type: ignore[misc]


class TestTelegramPost:
    def test_valid_post(self) -> None:
        text = "x" * 500
        post = TelegramPost(text=text, article_url="http://example.com")
        assert len(post.text) == 500
        assert post.article_url == "http://example.com"

    def test_too_short_raises(self) -> None:
        with pytest.raises(ValueError, match="500-800 chars"):
            TelegramPost(text="short", article_url="http://example.com")

    def test_too_long_raises(self) -> None:
        with pytest.raises(ValueError, match="500-800 chars"):
            TelegramPost(text="x" * 801, article_url="http://example.com")

    def test_max_boundary(self) -> None:
        post = TelegramPost(text="x" * 800, article_url="http://example.com")
        assert len(post.text) == 800


class TestLinkedInPost:
    def test_valid_post(self) -> None:
        text = "x" * 1200
        post = LinkedInPost(text=text, article_url="http://example.com")
        assert len(post.text) == 1200

    def test_too_short_raises(self) -> None:
        with pytest.raises(ValueError, match="1200-1500 chars"):
            LinkedInPost(text="short", article_url="http://example.com")

    def test_too_long_raises(self) -> None:
        with pytest.raises(ValueError, match="1200-1500 chars"):
            LinkedInPost(text="x" * 1501, article_url="http://example.com")

    def test_max_boundary(self) -> None:
        post = LinkedInPost(text="x" * 1500, article_url="http://example.com")
        assert len(post.text) == 1500


class TestPublishResult:
    def test_success(self) -> None:
        result = PublishResult(
            platform="telegram", success=True, message_id="123"
        )
        assert result.success is True
        assert result.error is None

    def test_failure(self) -> None:
        result = PublishResult(
            platform="linkedin", success=False, error="Auth failed"
        )
        assert result.success is False
        assert result.error == "Auth failed"
