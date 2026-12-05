"""Alembic configuration, target-separation safety, and migration path tests."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.engine.url import make_url

from app.core.config import Settings, get_settings

BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"


def _normalize_target(raw_url: str) -> tuple[str, int, str]:
    """Extract normalized (host, port, database) without exposing credentials."""
    parsed = make_url(raw_url)
    host = (parsed.host or "localhost").lower()
    port = parsed.port or 5432
    database = (parsed.database or "").lstrip("/")
    return (host, port, database)


def assert_distinct_test_database_target(test_url: str, runtime_url: str | None) -> None:
    """Fail if TEST_DATABASE_URL points to the same target as DATABASE_URL."""
    if not runtime_url:
        return
    if _normalize_target(test_url) == _normalize_target(runtime_url):
        raise RuntimeError(
            "Safety error: TEST_DATABASE_URL targets the same host, port, and database "
            "as DATABASE_URL. Configure a dedicated isolated test database."
        )


def _make_alembic_config(db_url: str | None = None) -> Config:
    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    if db_url:
        # Pass via attributes to avoid configparser '%' interpolation on encoded credentials.
        cfg.attributes["database_url"] = db_url
    return cfg


def test_alembic_has_single_baseline_head() -> None:
    cfg = _make_alembic_config()
    script = ScriptDirectory.from_config(cfg)
    assert script.get_heads() == ["0001_baseline"]


def test_settings_loads_test_database_url_from_dotenv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        "TEST_DATABASE_URL=postgresql+psycopg://postgres:placeholder@localhost:5432/annapurna_test\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=dotenv)
    assert settings.test_database_url is not None
    assert _normalize_target(settings.test_database_url) == ("localhost", 5432, "annapurna_test")


def test_alembic_config_handles_percent_encoded_credentials() -> None:
    synthetic_url = "postgresql+psycopg://user:p%40ss%25word@localhost:5432/annapurna_test"
    cfg = _make_alembic_config(db_url=synthetic_url)
    assert cfg.attributes["database_url"] == synthetic_url
    parsed = make_url(cfg.attributes["database_url"])
    assert parsed.password == "p@ss%word"


def test_runtime_and_test_database_targets_must_be_distinct() -> None:
    runtime_url = "postgresql+psycopg://app_user:secret1@LocalHost/annapurna_dev?sslmode=disable"
    matching_test = "postgresql+psycopg://test_user:secret2@localhost:5432/annapurna_dev"
    distinct_test = "postgresql+psycopg://test_user:secret2@localhost:5432/annapurna_test"

    with pytest.raises(RuntimeError, match="same host, port, and database"):
        assert_distinct_test_database_target(matching_test, runtime_url)

    assert_distinct_test_database_target(distinct_test, runtime_url)


def test_alembic_upgrade_head_on_isolated_test_db() -> None:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured; skipping isolated PostgreSQL migration test.")

    assert_distinct_test_database_target(test_db_url, settings.database_url)

    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url)
    try:
        with engine.connect() as conn:
            version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert version == "0001_baseline"
    finally:
        engine.dispose()
