"""SQLite storage layer for deduplication and publish history."""

from __future__ import annotations

from pathlib import Path

import aiosqlite
import structlog

from src.exceptions import StorageError
from src.storage.models import PublishResult

logger = structlog.get_logger()

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS published_articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_url TEXT NOT NULL,
    platform TEXT NOT NULL,
    success INTEGER NOT NULL,
    error TEXT,
    message_id TEXT,
    published_at TEXT NOT NULL,
    UNIQUE(article_url, platform)
);
"""


class Database:
    """Async SQLite database for tracking published articles."""

    def __init__(self, database_url: str) -> None:
        path = database_url.replace("sqlite:///", "")
        self._db_path = Path(path)
        self._conn: aiosqlite.Connection | None = None

    async def initialize(self) -> None:
        """Create database and tables if they don't exist."""
        try:
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
            self._conn = await aiosqlite.connect(self._db_path)
            self._conn.row_factory = aiosqlite.Row
            await self._conn.execute(_CREATE_TABLE_SQL)
            await self._conn.commit()
            logger.info("database_initialized", path=str(self._db_path))
        except Exception as exc:
            raise StorageError(f"Failed to initialize database: {exc}") from exc

    async def close(self) -> None:
        """Close the database connection."""
        if self._conn:
            await self._conn.close()
            self._conn = None

    def _ensure_connected(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise StorageError("Database not initialized — call initialize() first")
        return self._conn

    async def is_published(self, article_url: str) -> bool:
        """Check if an article URL has already been published to any platform."""
        conn = self._ensure_connected()
        try:
            cursor = await conn.execute(
                "SELECT 1 FROM published_articles WHERE article_url = ? LIMIT 1",
                (article_url,),
            )
            row = await cursor.fetchone()
            return row is not None
        except Exception as exc:
            raise StorageError(f"Dedup check failed: {exc}") from exc

    async def is_published_to(self, article_url: str, platform: str) -> bool:
        """Check if an article was published to a specific platform."""
        conn = self._ensure_connected()
        try:
            cursor = await conn.execute(
                "SELECT 1 FROM published_articles "
                "WHERE article_url = ? AND platform = ? LIMIT 1",
                (article_url, platform),
            )
            row = await cursor.fetchone()
            return row is not None
        except Exception as exc:
            raise StorageError(f"Platform dedup check failed: {exc}") from exc

    async def mark_published(
        self,
        article_url: str,
        platform: str,
        result: PublishResult,
    ) -> None:
        """Record that an article was published to a platform."""
        conn = self._ensure_connected()
        try:
            await conn.execute(
                "INSERT OR REPLACE INTO published_articles "
                "(article_url, platform, success, error, message_id, published_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    article_url,
                    platform,
                    int(result.success),
                    result.error,
                    result.message_id,
                    result.timestamp.isoformat(),
                ),
            )
            await conn.commit()
            logger.info(
                "article_marked_published",
                url=article_url,
                platform=platform,
                success=result.success,
            )
        except Exception as exc:
            raise StorageError(f"Failed to mark published: {exc}") from exc

    async def get_history(self, limit: int = 50) -> list[dict[str, str | int]]:
        """Return recent publish history."""
        conn = self._ensure_connected()
        try:
            cursor = await conn.execute(
                "SELECT article_url, platform, success, error, message_id, published_at "
                "FROM published_articles ORDER BY published_at DESC LIMIT ?",
                (limit,),
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]  # type: ignore[arg-type]
        except Exception as exc:
            raise StorageError(f"Failed to fetch history: {exc}") from exc
