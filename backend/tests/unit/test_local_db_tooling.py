"""Unit tests for local PostgreSQL tooling, seed guards, and secret redaction."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from app.core.config import get_settings
from app.db.session import dispose_engine
from scripts import release_smoke_check, seed_demo_data

ROOT_DIR = Path(__file__).resolve().parents[3]


def _load_local_db_module():
    spec = importlib.util.spec_from_file_location(
        "local_db",
        ROOT_DIR / "infra" / "scripts" / "local_db.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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
    local_db = _load_local_db_module()
    monkeypatch.setattr(local_db, "INFRA_DIR", tmp_path)
    monkeypatch.setattr(local_db.shutil, "which", lambda _: "docker")
    rc = local_db.db_up()
    assert rc == 1
    assert "infra/.env not found" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("app_env", "database_url"),
    [
        ("production", "postgresql+psycopg://app:pw@localhost:5432/annapurna_dev"),
        ("staging", "postgresql+psycopg://app:pw@localhost:5432/annapurna_dev"),
        ("", "postgresql+psycopg://app:pw@localhost:5432/annapurna_dev"),
        (None, "postgresql+psycopg://app:pw@localhost:5432/annapurna_dev"),
        ("development", "postgresql+psycopg://app:pw@db.staging.internal:5432/annapurna_dev"),
        ("development", "postgresql+psycopg://app:pw@203.0.113.10:5432/annapurna_dev"),
        ("development", None),
        ("development", ""),
        ("development", "not-a-valid-url"),
        ("development", "sqlite:///local.db"),
    ],
)
def test_db_reset_refuses_unsafe_env_or_remote_database(
    monkeypatch,
    capsys,
    app_env: str | None,
    database_url: str | None,
) -> None:
    local_db = _load_local_db_module()
    monkeypatch.setattr(local_db, "_read_backend_dotenv", lambda: {})
    if app_env is None:
        monkeypatch.delenv("APP_ENV", raising=False)
    else:
        monkeypatch.setenv("APP_ENV", app_env)
    if database_url is None:
        monkeypatch.delenv("DATABASE_URL", raising=False)
    else:
        monkeypatch.setenv("DATABASE_URL", database_url)

    called: list[list[str]] = []
    monkeypatch.setattr(local_db, "_run", lambda cmd, **_: called.append(cmd) or 0)

    rc = local_db.db_reset()
    assert rc == 1
    assert called == []
    assert "db-reset refused" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("app_env", "host"),
    [
        ("development", "localhost"),
        ("dev", "127.0.0.1"),
        ("local", "[::1]"),
    ],
)
def test_db_reset_allows_explicit_local_development_only(
    monkeypatch,
    app_env: str,
    host: str,
) -> None:
    local_db = _load_local_db_module()
    monkeypatch.setattr(local_db, "_read_backend_dotenv", lambda: {})
    monkeypatch.setenv("APP_ENV", app_env)
    monkeypatch.setenv(
        "DATABASE_URL",
        f"postgresql+psycopg://annapurna_app:localpw@{host}:5432/annapurna_dev",
    )

    called: list[list[str]] = []
    monkeypatch.setattr(local_db, "_run", lambda cmd, **_: called.append(cmd) or 0)

    rc = local_db.db_reset()
    assert rc == 0
    assert len(called) == 2
    assert called[0][-2:] == ["downgrade", "base"]
    assert called[1][-2:] == ["upgrade", "head"]
