"""Typed environment settings for the Annapurna backend."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables and optional .env file."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Annapurna Farm Fresh & Organics API"
    app_env: str = "development"

    database_url: str | None = None
    test_database_url: str | None = None

    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_timeout: int = 30
    db_echo: bool = False

    def require_database_url(self) -> str:
        """Return the configured database URL or raise a clear configuration error."""
        if not self.database_url:
            raise RuntimeError(
                "DATABASE_URL is not configured. Set DATABASE_URL in the environment or .env."
            )
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance per process."""
    return Settings()
