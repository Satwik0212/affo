"""Unit tests for local PostgreSQL tooling, seed guards, and secret redaction."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from app.core.config import get_settings
from app.db.session import dispose_engine
from scripts import release_smoke_check, seed_demo_data

ROOT_DIR = Path(__file__).resolve().parents[3]


def test_seed_demo_data_refuses_production(monkeypatch, capsys) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://appuser:StrongPass123!@db.internal:5432/annapurna_prod",
    )
    monkeypatch.setenv("CORS_ORIGINS", '["https://annapurna.example.com"]')
    get_settings.cache_clear()
    try:
        rc = seed_demo_data.main()
        assert rc == 1
        assert "cannot run when APP_ENV=production" in capsys.readouterr().err
    finally:
        get_settings.cache_clear()


def test_release_smoke_check_redacts_invalid_db_credentials(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://baduser:VerySecretPass99@127.0.0.1:59999/nonexistent_db",
    )
    get_settings.cache_clear()
    dispose_engine()
    try:
        with pytest.raises(RuntimeError) as exc_info:
            release_smoke_check.verify_database_at_head("0006_engagement_ops_schema")
        msg = str(exc_info.value)
        assert "VerySecretPass99" not in msg
    finally:
        dispose_engine()
        get_settings.cache_clear()


def test_local_db_cli_db_up_requires_infra_env(monkeypatch, tmp_path, capsys) -> None:
    spec = importlib.util.spec_from_file_location(
        "local_db",
        ROOT_DIR / "infra" / "scripts" / "local_db.py",
    )
    assert spec is not None and spec.loader is not None
    local_db = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(local_db)

    monkeypatch.setattr(local_db, "INFRA_DIR", tmp_path)
    monkeypatch.setattr(local_db.shutil, "which", lambda _: "docker")
    rc = local_db.db_up()
    assert rc == 1
    assert "infra/.env not found" in capsys.readouterr().err
