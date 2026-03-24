"""Tests for Telegram post generation."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.exceptions import GeneratorError
from src.generator.telegram import TelegramFormatter
from src.storage.models import Article


def _make_article() -> Article:
    return Article(
        url="https://anthropic.com/news/test",
        title="Test Article",
        source="Anthropic",
        content_summary="This is a test article about AI.",
    )


def _mock_response(text: str) -> MagicMock:
    content_block = MagicMock()
    content_block.text = text
    response = MagicMock()
    response.content = [content_block]
    return response


class TestTelegramFormatter:
    async def test_successful_generation(self) -> None:
        formatter = TelegramFormatter(api_key="test-key")
        valid_text = "x" * 600  # 500-800 chars

        with patch.object(
            formatter._client.messages,
            "create",
            new_callable=AsyncMock,
            return_value=_mock_response(valid_text),
        ):
            post = await formatter.generate(_make_article())

        assert post.text == valid_text
        assert post.article_url == "https://anthropic.com/news/test"

    async def test_retries_on_invalid_length(self) -> None:
        formatter = TelegramFormatter(api_key="test-key")
        short_text = "too short"
        valid_text = "x" * 600

        with patch.object(
            formatter._client.messages,
            "create",
            new_callable=AsyncMock,
            side_effect=[
                _mock_response(short_text),
                _mock_response(valid_text),
            ],
        ):
            post = await formatter.generate(_make_article())

        assert len(post.text) == 600

    async def test_fails_after_max_retries(self) -> None:
        formatter = TelegramFormatter(api_key="test-key")
        short_text = "too short"

        with patch.object(
            formatter._client.messages,
            "create",
            new_callable=AsyncMock,
            return_value=_mock_response(short_text),
        ), pytest.raises(GeneratorError, match="Failed to generate"):
            await formatter.generate(_make_article())

    async def test_api_error_raises_generator_error(self) -> None:
        import anthropic

        formatter = TelegramFormatter(api_key="test-key")

        with patch.object(
            formatter._client.messages,
            "create",
            new_callable=AsyncMock,
            side_effect=anthropic.APIError(
                message="Server error",
                request=MagicMock(),
                body=None,
            ),
        ), pytest.raises(GeneratorError, match="Claude API error"):
            await formatter.generate(_make_article())
