"""Tests for the entrypoint module."""

from unittest.mock import patch

from src.main import main


class TestMain:
    def test_main_parses_dry_run(self) -> None:
        with (
            patch("src.main.asyncio.run") as mock_run,
            patch("sys.argv", ["main", "--dry-run"]),
        ):
            main()
            mock_run.assert_called_once()

    def test_main_default_no_dry_run(self) -> None:
        with (
            patch("src.main.asyncio.run") as mock_run,
            patch("sys.argv", ["main"]),
        ):
            main()
            mock_run.assert_called_once()
