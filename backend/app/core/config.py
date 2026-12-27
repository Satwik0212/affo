"""Typed environment settings for the Annapurna backend."""

import json
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlparse

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.core.logging import redact_sensitive_text

BACKEND_DIR = Path(__file__).resolve().parents[2]
_LOCALHOST_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "0.0.0.0"})
_PLACEHOLDER_MARKERS = (
    "change_me",
    "changeme",
    "placeholder",
    "your_password",
    "your-secret",
    "demo_secret",
    "demo_password",
    "replace_me",
)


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
    trusted_proxy_ips: Annotated[list[str], NoDecode] = []
    allow_api_docs_in_production: bool = False
    app_secret_key: str | None = None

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

    imagekit_public_key: str | None = None
    imagekit_private_key: str | None = None
    imagekit_url_endpoint: str | None = None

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
        """Return False in production unless explicitly enabled."""
        if self.is_production:
            return bool(self.allow_api_docs_in_production)
        return True

    @property
    def fastapi_docs_kwargs(self) -> dict[str, str | None]:
        """Return FastAPI docs_url/redoc_url/openapi_url kwargs for the active environment."""
        if not self.api_docs_enabled:
            return {"docs_url": None, "redoc_url": None, "openapi_url": None}
        return {"docs_url": "/docs", "redoc_url": "/redoc", "openapi_url": "/openapi.json"}

    @field_validator("trusted_proxy_ips", mode="before")
    @classmethod
    def parse_trusted_proxy_ips(cls, value: object) -> list[str]:
        """Parse trusted proxy IPs from a JSON array string, comma-separated string, or sequence."""
        if value is None:
            return []
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                parsed = json.loads(raw)
                if not isinstance(parsed, list):
                    raise ValueError("TRUSTED_PROXY_IPS JSON value must be a list of strings.")
                return [str(item).strip() for item in parsed if str(item).strip()]
            return [item.strip() for item in raw.split(",") if item.strip()]
        if isinstance(value, (list, tuple, set)):
            return [str(item).strip() for item in value if str(item).strip()]
        raise ValueError("TRUSTED_PROXY_IPS must be a list or comma-separated string.")

    @model_validator(mode="after")
    def validate_security_and_production_settings(self) -> "Settings":
        """Validate cookie topology and fail closed on unsafe production settings."""
        if not self.session_cookie_name.strip() or any(
            ch.isspace() or ch == ";" for ch in self.session_cookie_name
        ):
            raise ValueError("SESSION_COOKIE_NAME must be a valid non-empty cookie name.")

        if not self.cookie_path.startswith("/"):
            raise ValueError("COOKIE_PATH must start with '/'.")

        if self.cookie_samesite == "none" and not self.effective_cookie_secure:
            raise ValueError("COOKIE_SAMESITE='none' requires COOKIE_SECURE=true.")

        if not self.is_production:
            return self

        if not self.database_url or not self.database_url.strip():
            raise ValueError("DATABASE_URL must be configured when APP_ENV=production.")

        db_lower = self.database_url.lower()
        if any(marker in db_lower for marker in _PLACEHOLDER_MARKERS):
            raise ValueError(
                "DATABASE_URL contains placeholder credentials when APP_ENV=production."
            )

        parsed_db = urlparse(self.database_url)
        db_host = (parsed_db.hostname or "").lower()
        if not parsed_db.scheme or not db_host:
            raise ValueError("DATABASE_URL must be a valid connection URL when APP_ENV=production.")
        if db_host in _LOCALHOST_HOSTS:
            raise ValueError(
                "Localhost DATABASE_URL host is forbidden when APP_ENV=production."
            )

        if self.db_echo:
            raise ValueError("DB_ECHO must be false when APP_ENV=production.")

        if self.cookie_secure is False:
            raise ValueError("COOKIE_SECURE cannot be false when APP_ENV=production.")

        if self.app_secret_key is not None:
            clean_secret = self.app_secret_key.strip()
            if not clean_secret or any(
                marker in clean_secret.lower() for marker in _PLACEHOLDER_MARKERS
            ):
                raise ValueError(
                    "APP_SECRET_KEY cannot be blank or a placeholder when APP_ENV=production."
                )
            if len(clean_secret) < 32:
                raise ValueError(
                    "APP_SECRET_KEY must be at least 32 characters when APP_ENV=production."
                )

        if not self.cors_origins:
            raise ValueError("CORS_ORIGINS must not be empty when APP_ENV=production.")

        for origin in self.cors_origins:
            if origin.strip() == "*":
                raise ValueError("Wildcard CORS origin '*' is forbidden when APP_ENV=production.")
            parsed = urlparse(origin)
            hostname = (parsed.hostname or "").lower()
            if not parsed.scheme or not hostname:
                raise ValueError(f"Invalid CORS origin in production: {origin!r}")
            if hostname in _LOCALHOST_HOSTS:
                raise ValueError(
                    f"Localhost CORS origin {origin!r} is forbidden when APP_ENV=production."
                )
            if parsed.scheme.lower() != "https":
                raise ValueError(
                    f"CORS origin {origin!r} must use https when APP_ENV=production."
                )
            if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
                raise ValueError(
                    f"CORS origin {origin!r} must not contain path, query, or fragment."
                )

        return self

    def require_database_url(self) -> str:
        """Return the configured database URL or raise a clear configuration error."""
        if not self.database_url:
            raise RuntimeError(
                "DATABASE_URL is not configured. Set DATABASE_URL in the environment or .env."
            )
        return self.database_url

    def safe_summary(self) -> dict[str, object]:
        """Return non-sensitive configuration diagnostics with credentials redacted."""
        return {
            "app_name": self.app_name,
            "app_env": self.app_env,
            "log_level": self.log_level,
            "cors_origins": list(self.cors_origins),
            "trusted_proxy_ips": list(self.trusted_proxy_ips),
            "api_docs_enabled": self.api_docs_enabled,
            "cookie_secure": self.effective_cookie_secure,
            "cookie_samesite": self.cookie_samesite,
            "database_url": (
                redact_sensitive_text(self.database_url) if self.database_url else None
            ),
            "app_secret_key": "[REDACTED]" if self.app_secret_key else None,
            "imagekit_public_key": self.imagekit_public_key,
            "imagekit_private_key": "[REDACTED]" if self.imagekit_private_key else None,
            "imagekit_url_endpoint": self.imagekit_url_endpoint,
        }

    def __repr__(self) -> str:
        return f"Settings({self.safe_summary()!r})"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance per process."""
    return Settings()
