"""Unit tests for F38 secure application configuration, secrets, and redaction."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.logging import redact_sensitive_text
from app.main import create_app


def test_production_config_rejects_placeholder_database_credentials() -> None:
    with pytest.raises(ValueError, match="placeholder"):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://postgres:CHANGE_ME@db.internal:5432/app",
            cors_origins=["https://annapurna.example.com"],
        )


def test_production_config_rejects_localhost_database_host() -> None:
    with pytest.raises(ValueError, match="Localhost DATABASE_URL"):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://appuser:strongpass@localhost:5432/app",
            cors_origins=["https://annapurna.example.com"],
        )


def test_production_config_rejects_db_echo() -> None:
    with pytest.raises(ValueError, match="DB_ECHO"):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://appuser:strongpass@db.internal:5432/app",
            cors_origins=["https://annapurna.example.com"],
            db_echo=True,
        )


def test_production_config_rejects_wildcard_http_and_path_origins() -> None:
    with pytest.raises(ValueError, match="Wildcard"):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://appuser:strongpass@db.internal:5432/app",
            cors_origins=["*"],
        )

    with pytest.raises(ValueError, match="https"):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://appuser:strongpass@db.internal:5432/app",
            cors_origins=["http://annapurna.example.com"],
        )

    with pytest.raises(ValueError, match="path"):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://appuser:strongpass@db.internal:5432/app",
            cors_origins=["https://annapurna.example.com/shop"],
        )


def test_production_config_rejects_insecure_cookies_and_samesite_none_mismatch() -> None:
    with pytest.raises(ValueError, match="COOKIE_SECURE"):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://appuser:strongpass@db.internal:5432/app",
            cors_origins=["https://annapurna.example.com"],
            cookie_secure=False,
        )

    with pytest.raises(ValueError, match="COOKIE_SAMESITE='none'"):
        Settings(
            app_env="development",
            cookie_samesite="none",
            cookie_secure=False,
        )


def test_production_config_rejects_placeholder_or_short_secret_key() -> None:
    with pytest.raises(ValueError, match="placeholder"):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://appuser:strongpass@db.internal:5432/app",
            cors_origins=["https://annapurna.example.com"],
            app_secret_key="CHANGE_ME_SECRET_KEY_1234567890123456",
        )

    with pytest.raises(ValueError, match="32 characters"):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://appuser:strongpass@db.internal:5432/app",
            cors_origins=["https://annapurna.example.com"],
            app_secret_key="too-short",
        )


def test_valid_production_config_disables_docs_unless_explicitly_enabled(monkeypatch) -> None:
    prod_settings = Settings(
        app_env="production",
        database_url="postgresql+psycopg://appuser:Str0ngPass!@db.internal:5432/annapurna_prod",
        cors_origins=["https://annapurna.example.com"],
        app_secret_key="A" * 40,
    )
    assert prod_settings.effective_cookie_secure is True
    assert prod_settings.api_docs_enabled is False

    # repr() and safe_summary() never leak secrets or DB credentials
    rendered = repr(prod_settings)
    assert "Str0ngPass!" not in rendered
    assert "A" * 40 not in rendered
    assert "[REDACTED]" in rendered

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://appuser:Str0ngPass!@db.internal:5432/annapurna_prod",
    )
    monkeypatch.setenv("CORS_ORIGINS", '["https://annapurna.example.com"]')
    monkeypatch.setenv("ALLOW_API_DOCS_IN_PRODUCTION", "false")
    get_settings.cache_clear()
    try:
        app = create_app()
        with TestClient(app) as client:
            assert client.get("/docs").status_code == 404
            assert client.get("/redoc").status_code == 404
            assert client.get("/openapi.json").status_code == 404

        monkeypatch.setenv("ALLOW_API_DOCS_IN_PRODUCTION", "true")
        get_settings.cache_clear()
        app_with_docs = create_app()
        with TestClient(app_with_docs) as client:
            assert client.get("/openapi.json").status_code == 200
    finally:
        get_settings.cache_clear()


def test_redact_sensitive_text_masks_db_urls_and_tokens() -> None:
    raw = (
        "Failed connecting to postgresql+psycopg://postgres:SuperSecret99@db.internal:5432/app "
        "with Bearer tok_abc123"
    )
    redacted = redact_sensitive_text(raw)
    assert "SuperSecret99" not in redacted
    assert "tok_abc123" not in redacted
    assert "[REDACTED]" in redacted
