"""Abstract base class for publishers."""

from __future__ import annotations

import abc
import asyncio

import structlog

from src.exceptions import PublisherError
from src.storage.models import PublishResult

logger = structlog.get_logger()

MAX_RETRIES = 3
BACKOFF_BASE = 2.0


class BasePublisher(abc.ABC):
    """Base class for all platform publishers."""

    platform_name: str = ""
    _dry_run: bool = False

    def __init__(self, dry_run: bool = False) -> None:
        self._dry_run = dry_run

    async def publish_with_retry(
        self, post_text: str, **kwargs: str
    ) -> PublishResult:
        """Publish with exponential backoff retry."""
        last_error: Exception | None = None

        for attempt in range(MAX_RETRIES):
            try:
                if self._dry_run:
                    logger.info(
                        "dry_run_publish",
                        platform=self.platform_name,
                        text_length=len(post_text),
                    )
                    return PublishResult(
                        platform=self.platform_name,
                        success=True,
                        message_id="dry-run",
                    )
                return await self.publish(post_text, **kwargs)
            except PublisherError as exc:
                last_error = exc
                wait = BACKOFF_BASE ** attempt
                logger.warning(
                    "publish_retry",
                    platform=self.platform_name,
                    attempt=attempt,
                    wait=wait,
                    error=str(exc),
                )
                await asyncio.sleep(wait)

        error_msg = str(last_error) if last_error else "Unknown error"
        return PublishResult(
            platform=self.platform_name,
            success=False,
            error=error_msg,
        )

    @abc.abstractmethod
    async def publish(self, post_text: str, **kwargs: str) -> PublishResult:
        """Publish content to the platform. Implementations should raise
        PublisherError on transient failures for retry."""

    async def close(self) -> None:  # noqa: B027
        """Clean up resources. Override in subclasses if needed."""
