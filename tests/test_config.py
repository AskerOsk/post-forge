"""Tests for configuration management."""


import pytest

from src.config import Settings


class TestSettings:
    """Test Pydantic settings loading."""

    def test_defaults(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        settings = Settings()  # type: ignore[call-arg]
        assert settings.anthropic_api_key == "test-key"
        assert settings.database_url == "sqlite:///data/pipeline.db"
        assert settings.log_level == "INFO"
        assert settings.telegram_bot_token == ""
        assert settings.linkedin_access_token == ""

    def test_all_fields_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "tg-token")
        monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "@mychannel")
        monkeypatch.setenv("LINKEDIN_ACCESS_TOKEN", "li-token")
        monkeypatch.setenv("LINKEDIN_PERSON_ID", "urn:li:person:123")
        monkeypatch.setenv("DATABASE_URL", "sqlite:///custom.db")
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")

        settings = Settings()  # type: ignore[call-arg]
        assert settings.anthropic_api_key == "sk-ant-test"
        assert settings.telegram_bot_token == "tg-token"
        assert settings.telegram_channel_id == "@mychannel"
        assert settings.linkedin_access_token == "li-token"
        assert settings.linkedin_person_id == "urn:li:person:123"
        assert settings.database_url == "sqlite:///custom.db"
        assert settings.log_level == "DEBUG"

    def test_missing_required_key_raises(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        # Clear any .env file influence
        monkeypatch.setattr(
            "pydantic_settings.BaseSettings.model_config",
            {"env_file": None},
            raising=False,
        )
        with pytest.raises(Exception):
            Settings(_env_file=None)  # type: ignore[call-arg]
