"""Typed environment settings for the Annapurna backend."""

from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from pydantic import Field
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
    log_level: str = "INFO"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    session_cookie_name: str = "affo_session"
    session_ttl_days: int = Field(default=14, ge=1)

    database_url: str | None = None
    test_database_url: str | None = None

    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_timeout: int = 30
    db_echo: bool = False

    inventory_reservation_ttl_minutes: int = Field(default=15, ge=1)
    checkout_quote_ttl_minutes: int = Field(default=10, ge=1)
    idempotency_ttl_hours: int = Field(default=24, ge=1)

    @property
    def reservation_ttl(self) -> timedelta:
        """Return the configured inventory reservation TTL as a timedelta."""
        return timedelta(minutes=self.inventory_reservation_ttl_minutes)

    @property
    def quote_ttl(self) -> timedelta:
        """Return the configured advisory checkout quote TTL as a timedelta."""
        return timedelta(minutes=self.checkout_quote_ttl_minutes)

    @property
    def idempotency_ttl(self) -> timedelta:
        """Return the configured idempotency record TTL as a timedelta."""
        return timedelta(hours=self.idempotency_ttl_hours)

    @property
    def session_ttl(self) -> timedelta:
        """Return the configured user session TTL as a timedelta."""
        return timedelta(days=self.session_ttl_days)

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
