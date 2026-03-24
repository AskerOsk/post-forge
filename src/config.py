"""Configuration management via Pydantic Settings."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    anthropic_api_key: str = Field(description="Claude API key")
    telegram_bot_token: str = Field(default="", description="Telegram bot token")
    telegram_channel_id: str = Field(default="", description="Target Telegram channel")
    linkedin_access_token: str = Field(default="", description="LinkedIn OAuth token")
    linkedin_person_id: str = Field(default="", description="LinkedIn author URN")
    database_url: str = Field(
        default="sqlite:///data/pipeline.db",
        description="SQLite database URL",
    )
    log_level: str = Field(default="INFO", description="Logging level")


def get_settings() -> Settings:
    """Create and return application settings."""
    return Settings()  # type: ignore[call-arg]
