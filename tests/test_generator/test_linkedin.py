"""Tests for LinkedIn post generation."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.exceptions import GeneratorError
from src.generator.linkedin import LinkedInFormatter
from src.storage.models import Article


def _make_article() -> Article:
    return Article(
        url="https://openai.com/blog/test",
        title="Test Article",
        source="OpenAI",
        content_summary="This is a test article.",
    )


def _mock_response(text: str) -> MagicMock:
    content_block = MagicMock()
    content_block.text = text
    response = MagicMock()
    response.content = [content_block]
    return response


class TestLinkedInFormatter:
    async def test_successful_generation(self) -> None:
        formatter = LinkedInFormatter(api_key="test-key")
        valid_text = "x" * 1300  # 1200-1500 chars

        with patch.object(
            formatter._client.messages,
            "create",
            new_callable=AsyncMock,
            return_value=_mock_response(valid_text),
        ):
            post = await formatter.generate(_make_article())

        assert post.text == valid_text
        assert post.article_url == "https://openai.com/blog/test"

    async def test_retries_on_invalid_length(self) -> None:
        formatter = LinkedInFormatter(api_key="test-key")
        short_text = "too short"
        valid_text = "x" * 1300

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

        assert len(post.text) == 1300

    async def test_fails_after_max_retries(self) -> None:
        formatter = LinkedInFormatter(api_key="test-key")
        short_text = "too short"

        with patch.object(
            formatter._client.messages,
            "create",
            new_callable=AsyncMock,
            return_value=_mock_response(short_text),
        ), pytest.raises(GeneratorError, match="Failed to generate"):
            await formatter.generate(_make_article())
