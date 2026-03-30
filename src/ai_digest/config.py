"""Configuration for AI Digest."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Digest settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    telethon_api_id: int = Field(description="Telegram API ID for Telethon")
    telethon_api_hash: str = Field(description="Telegram API Hash for Telethon")
    digest_model: str = Field(default="haiku", description="Claude model for digest generation")
    output_dir: Path = Field(default=Path("./output"), description="Directory for saved digests")
    channels_path: Path = Field(default=Path("./channels.yaml"), description="Path to channels YAML config")
    session_path: str = Field(default="./data/telethon", description="Telethon session file path")

    # Optional: Telegram delivery
    telegram_bot_token: str = Field(default="", description="Bot token for sending digest")
    telegram_chat_id: int = Field(default=0, description="Chat ID to send digest to")


def get_settings() -> Settings:
    """Get settings instance."""
    return Settings()
