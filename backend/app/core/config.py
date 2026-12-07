"""Typed environment settings for the Annapurna backend."""

from datetime import timedelta
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
_LOCALHOST_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "0.0.0.0"})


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
    cookie_secure: bool | None = None
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_domain: str | None = None
    cookie_path: str = "/"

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

    @property
    def is_production(self) -> bool:
        """Return True when running in production environment."""
        return self.app_env.strip().lower() == "production"

    @property
    def effective_cookie_secure(self) -> bool:
        """Return whether session cookies must set the Secure attribute."""
        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.is_production

    @property
    def api_docs_enabled(self) -> bool:
        """Return False in production so OpenAPI/Swagger/ReDoc are disabled."""
        return not self.is_production

    @property
    def fastapi_docs_kwargs(self) -> dict[str, str | None]:
        """Return FastAPI docs_url/redoc_url/openapi_url kwargs for the active environment."""
        if self.is_production:
            return {"docs_url": None, "redoc_url": None, "openapi_url": None}
        return {"docs_url": "/docs", "redoc_url": "/redoc", "openapi_url": "/openapi.json"}

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        """Fail closed in production when required security/database settings are unsafe."""
        if not self.is_production:
            return self

        if not self.database_url or not self.database_url.strip():
            raise ValueError("DATABASE_URL must be configured when APP_ENV=production.")

        if not self.cors_origins:
            raise ValueError("CORS_ORIGINS must not be empty when APP_ENV=production.")

        for origin in self.cors_origins:
            parsed = urlparse(origin)
            hostname = (parsed.hostname or "").lower()
            if not parsed.scheme or not hostname:
                raise ValueError(f"Invalid CORS origin in production: {origin!r}")
            if hostname in _LOCALHOST_HOSTS:
                raise ValueError(
                    f"Localhost CORS origin {origin!r} is forbidden when APP_ENV=production."
                )

        return self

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
