"""Shared test fixtures."""

from pathlib import Path

import pytest

from src.storage.db import Database


@pytest.fixture
async def db(tmp_path: Path) -> Database:
    """Create a temporary database for testing."""
    db_url = f"sqlite:///{tmp_path}/test.db"
    database = Database(db_url)
    await database.initialize()
    yield database  # type: ignore[misc]
    await database.close()
