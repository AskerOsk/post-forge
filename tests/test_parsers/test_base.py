"""Tests for the base parser."""

import httpx
import pytest
import respx

from src.exceptions import ParserError, RateLimitError, TimeoutError
from src.parsers.base import BaseParser
from src.storage.models import Article


class ConcreteParser(BaseParser):
    """Concrete implementation for testing."""

    source_name = "Test"

    async def fetch_articles(self) -> list[Article]:
        response = await self._fetch_with_retry("https://example.com/feed")
        return [
            Article(
                url="https://example.com/1",
                title="Test",
                source="Test",
                content_summary=response.text[:100],
            )
        ]


class TestBaseParser:
    async def test_successful_fetch(self) -> None:
        parser = ConcreteParser()
        with respx.mock:
            respx.get("https://example.com/feed").mock(
                return_value=httpx.Response(200, text="OK")
            )
            articles = await parser.fetch_articles()
        assert len(articles) == 1
        await parser.close()

    async def test_http_error_raises_parser_error(self) -> None:
        parser = ConcreteParser()
        with respx.mock:
            respx.get("https://example.com/feed").mock(
                return_value=httpx.Response(500)
            )
            with pytest.raises(ParserError, match="HTTP 500"):
                await parser.fetch_articles()
        await parser.close()

    async def test_rate_limit_retries(self) -> None:
        parser = ConcreteParser()
        with respx.mock:
            route = respx.get("https://example.com/feed")
            route.side_effect = [
                httpx.Response(429),
                httpx.Response(429),
                httpx.Response(429),
            ]
            with pytest.raises(RateLimitError):
                await parser.fetch_articles()
        await parser.close()

    async def test_timeout_retries(self) -> None:
        parser = ConcreteParser()
        with respx.mock:
            route = respx.get("https://example.com/feed")
            route.side_effect = httpx.ReadTimeout("timeout")
            with pytest.raises(TimeoutError):
                await parser.fetch_articles()
        await parser.close()

    async def test_close_client(self) -> None:
        parser = ConcreteParser()
        with respx.mock:
            respx.get("https://example.com/feed").mock(
                return_value=httpx.Response(200, text="OK")
            )
            await parser.fetch_articles()
        assert parser._client is not None
        await parser.close()
        assert parser._client is None
