"""Application configuration loaded from environment variables / .env file.

All settings are read once into a typed `Settings` object via pydantic-settings.
Secrets (the OpenAI API key) never appear in code — they come from `.env`.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings sourced from the environment / `.env`."""

    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    api_base_url: str = "http://localhost:8000"
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached `Settings` instance (read from the environment once)."""
    return Settings()


# Convenient module-level singleton for direct imports.
settings = get_settings()
