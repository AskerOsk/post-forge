"""Data models for the PostForge pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


def _utcnow() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class Article:
    """Parsed blog article from an AI company source."""

    url: str
    title: str
    source: str
    content_summary: str
    published_date: datetime | None = None
    author: str | None = None

    def __post_init__(self) -> None:
        if not self.url:
            raise ValueError("Article url must not be empty")
        if not self.title:
            raise ValueError("Article title must not be empty")
        if not self.source:
            raise ValueError("Article source must not be empty")


@dataclass(frozen=True)
class TelegramPost:
    """Generated Telegram post (500-800 chars, Russian)."""

    text: str
    article_url: str
    created_at: datetime = field(default_factory=_utcnow)

    MIN_LENGTH: int = field(default=500, init=False, repr=False)
    MAX_LENGTH: int = field(default=800, init=False, repr=False)

    def __post_init__(self) -> None:
        if not self.MIN_LENGTH <= len(self.text) <= self.MAX_LENGTH:
            raise ValueError(
                f"Telegram post must be {self.MIN_LENGTH}-{self.MAX_LENGTH} chars, "
                f"got {len(self.text)}"
            )


@dataclass(frozen=True)
class LinkedInPost:
    """Generated LinkedIn post (1200-1500 chars, English)."""

    text: str
    article_url: str
    created_at: datetime = field(default_factory=_utcnow)

    MIN_LENGTH: int = field(default=1200, init=False, repr=False)
    MAX_LENGTH: int = field(default=1500, init=False, repr=False)

    def __post_init__(self) -> None:
        if not self.MIN_LENGTH <= len(self.text) <= self.MAX_LENGTH:
            raise ValueError(
                f"LinkedIn post must be {self.MIN_LENGTH}-{self.MAX_LENGTH} chars, "
                f"got {len(self.text)}"
            )


@dataclass(frozen=True)
class PublishResult:
    """Outcome of a publish operation."""

    platform: str
    success: bool
    timestamp: datetime = field(default_factory=_utcnow)
    error: str | None = None
    message_id: str | None = None
