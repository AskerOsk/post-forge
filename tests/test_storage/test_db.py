"""Tests for the SQLite storage layer."""

from datetime import datetime
from pathlib import Path

import pytest

from src.exceptions import StorageError
from src.storage.db import Database
from src.storage.models import PublishResult


@pytest.fixture
async def db(tmp_path: Path) -> Database:
    """Create a temporary database for testing."""
    db_url = f"sqlite:///{tmp_path}/test.db"
    database = Database(db_url)
    await database.initialize()
    yield database  # type: ignore[misc]
    await database.close()


class TestDatabase:
    async def test_initialize_creates_db(self, tmp_path: Path) -> None:
        db_path = tmp_path / "subdir" / "test.db"
        database = Database(f"sqlite:///{db_path}")
        await database.initialize()
        assert db_path.exists()
        await database.close()

    async def test_is_published_false_for_new(self, db: Database) -> None:
        assert await db.is_published("https://example.com/new") is False

    async def test_mark_and_check_published(self, db: Database) -> None:
        url = "https://anthropic.com/news/test"
        result = PublishResult(
            platform="telegram",
            success=True,
            timestamp=datetime(2026, 3, 24),
            message_id="42",
        )
        await db.mark_published(url, "telegram", result)
        assert await db.is_published(url) is True

    async def test_is_published_to_specific_platform(
        self, db: Database
    ) -> None:
        url = "https://example.com/article"
        result = PublishResult(platform="telegram", success=True)
        await db.mark_published(url, "telegram", result)

        assert await db.is_published_to(url, "telegram") is True
        assert await db.is_published_to(url, "linkedin") is False

    async def test_mark_published_both_platforms(self, db: Database) -> None:
        url = "https://example.com/article"
        tg = PublishResult(platform="telegram", success=True)
        li = PublishResult(platform="linkedin", success=True)
        await db.mark_published(url, "telegram", tg)
        await db.mark_published(url, "linkedin", li)

        assert await db.is_published_to(url, "telegram") is True
        assert await db.is_published_to(url, "linkedin") is True

    async def test_get_history_empty(self, db: Database) -> None:
        history = await db.get_history()
        assert history == []

    async def test_get_history_returns_records(self, db: Database) -> None:
        url = "https://example.com/article"
        result = PublishResult(
            platform="telegram",
            success=True,
            timestamp=datetime(2026, 3, 24),
        )
        await db.mark_published(url, "telegram", result)
        history = await db.get_history()
        assert len(history) == 1
        assert history[0]["article_url"] == url

    async def test_get_history_respects_limit(self, db: Database) -> None:
        for i in range(10):
            result = PublishResult(platform="telegram", success=True)
            await db.mark_published(f"https://example.com/{i}", "telegram", result)
        history = await db.get_history(limit=5)
        assert len(history) == 5

    async def test_not_initialized_raises(self) -> None:
        database = Database("sqlite:///test.db")
        with pytest.raises(StorageError, match="not initialized"):
            await database.is_published("http://x")

    async def test_mark_published_replaces_on_conflict(
        self, db: Database
    ) -> None:
        url = "https://example.com/article"
        r1 = PublishResult(platform="telegram", success=False, error="failed")
        await db.mark_published(url, "telegram", r1)

        r2 = PublishResult(platform="telegram", success=True)
        await db.mark_published(url, "telegram", r2)

        history = await db.get_history()
        assert len(history) == 1
        assert history[0]["success"] == 1
