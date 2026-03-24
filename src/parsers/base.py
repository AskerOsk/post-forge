"""Abstract base class for blog parsers."""

from __future__ import annotations

import abc
from typing import TYPE_CHECKING

import httpx
import structlog

from src.exceptions import ParserError, RateLimitError, TimeoutError

if TYPE_CHECKING:
    from src.storage.models import Article

logger = structlog.get_logger()

DEFAULT_TIMEOUT = 30.0
MAX_RETRIES = 3
BACKOFF_BASE = 2.0


class BaseParser(abc.ABC):
    """Base class for all blog parsers.

    Provides shared HTTP client setup, retry logic, and the parser contract.
    """

    source_name: str = ""

    def __init__(self) -> None:
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=DEFAULT_TIMEOUT,
                follow_redirects=True,
                headers={"User-Agent": "PostForge/1.0 (+https://github.com/postforge)"},
            )
        return self._client

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def _fetch_with_retry(self, url: str) -> httpx.Response:
        """Fetch a URL with exponential backoff retry."""
        import asyncio

        client = await self._get_client()
        last_error: Exception | None = None

        for attempt in range(MAX_RETRIES):
            try:
                response = await client.get(url)
                if response.status_code == 429:
                    wait = BACKOFF_BASE ** attempt
                    logger.warning(
                        "rate_limited", url=url, attempt=attempt, wait=wait
                    )
                    await asyncio.sleep(wait)
                    continue
                response.raise_for_status()
                return response
            except httpx.TimeoutException as exc:
                last_error = exc
                wait = BACKOFF_BASE ** attempt
                logger.warning(
                    "request_timeout", url=url, attempt=attempt, wait=wait
                )
                await asyncio.sleep(wait)
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429:
                    wait = BACKOFF_BASE ** attempt
                    await asyncio.sleep(wait)
                    last_error = exc
                    continue
                raise ParserError(
                    f"HTTP {exc.response.status_code} fetching {url}"
                ) from exc
            except httpx.HTTPError as exc:
                raise ParserError(f"HTTP error fetching {url}: {exc}") from exc

        if isinstance(last_error, httpx.TimeoutException):
            raise TimeoutError(f"Timed out fetching {url} after {MAX_RETRIES} attempts")
        raise RateLimitError(f"Rate limited on {url} after {MAX_RETRIES} attempts")

    @abc.abstractmethod
    async def fetch_articles(self) -> list[Article]:
        """Fetch new articles from the blog source.

        Returns only articles that haven't been published yet.
        """
