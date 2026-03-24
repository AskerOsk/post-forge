"""Tests for AI article curation."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.exceptions import GeneratorError
from src.generator.curator import ArticleCurator, CurationDecision
from src.storage.models import Article


def _make_article() -> Article:
    return Article(
        url="https://anthropic.com/news/test",
        title="Test Article",
        source="Anthropic",
        content_summary="Major breakthrough in AI safety.",
    )


def _mock_response(text: str) -> MagicMock:
    content_block = MagicMock()
    content_block.text = text
    response = MagicMock()
    response.content = [content_block]
    return response


class TestCurationDecision:
    def test_publish_both(self) -> None:
        d = CurationDecision(decision="publish_both", reason="Important")
        assert d.should_publish_telegram is True
        assert d.should_publish_linkedin is True

    def test_publish_telegram_only(self) -> None:
        d = CurationDecision(decision="publish_telegram_only", reason="Minor")
        assert d.should_publish_telegram is True
        assert d.should_publish_linkedin is False

    def test_skip(self) -> None:
        d = CurationDecision(decision="skip", reason="Not relevant")
        assert d.should_publish_telegram is False
        assert d.should_publish_linkedin is False


class TestArticleCurator:
    async def test_publish_both_decision(self) -> None:
        curator = ArticleCurator(api_key="test-key")
        response_json = json.dumps(
            {"decision": "publish_both", "reason": "Major announcement"}
        )

        with patch.object(
            curator._client.messages,
            "create",
            new_callable=AsyncMock,
            return_value=_mock_response(response_json),
        ):
            decision = await curator.evaluate(_make_article())

        assert decision.decision == "publish_both"
        assert decision.reason == "Major announcement"

    async def test_skip_decision(self) -> None:
        curator = ArticleCurator(api_key="test-key")
        response_json = json.dumps(
            {"decision": "skip", "reason": "Rehash of old news"}
        )

        with patch.object(
            curator._client.messages,
            "create",
            new_callable=AsyncMock,
            return_value=_mock_response(response_json),
        ):
            decision = await curator.evaluate(_make_article())

        assert decision.decision == "skip"

    async def test_invalid_json_returns_skip(self) -> None:
        curator = ArticleCurator(api_key="test-key")

        with patch.object(
            curator._client.messages,
            "create",
            new_callable=AsyncMock,
            return_value=_mock_response("not valid json"),
        ):
            decision = await curator.evaluate(_make_article())

        assert decision.decision == "skip"

    async def test_invalid_decision_defaults_to_skip(self) -> None:
        curator = ArticleCurator(api_key="test-key")
        response_json = json.dumps(
            {"decision": "maybe", "reason": "Unsure"}
        )

        with patch.object(
            curator._client.messages,
            "create",
            new_callable=AsyncMock,
            return_value=_mock_response(response_json),
        ):
            decision = await curator.evaluate(_make_article())

        assert decision.decision == "skip"

    async def test_api_error_raises(self) -> None:
        import anthropic

        curator = ArticleCurator(api_key="test-key")

        with patch.object(
            curator._client.messages,
            "create",
            new_callable=AsyncMock,
            side_effect=anthropic.APIError(
                message="Server error",
                request=MagicMock(),
                body=None,
            ),
        ), pytest.raises(GeneratorError, match="Curation API error"):
            await curator.evaluate(_make_article())
