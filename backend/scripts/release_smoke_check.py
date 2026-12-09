"""Backend release-readiness smoke check CLI (Alembic single-head & DB readiness)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.core.logging import redact_sensitive_text
from app.db.session import get_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]


def verify_single_alembic_head(alembic_ini: Path | None = None) -> str:
    """Verify Alembic has exactly one head revision and return its ID."""
    ini_path = alembic_ini or (BACKEND_DIR / "alembic.ini")
    cfg = Config(str(ini_path))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    heads = ScriptDirectory.from_config(cfg).get_heads()
    if len(heads) != 1:
        raise RuntimeError(f"Expected exactly 1 Alembic head, found {len(heads)}: {heads}")
    return heads[0]


def verify_database_at_head(expected_head: str) -> None:
    """Verify the configured database is reachable and migrated to expected_head."""
    engine = get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    except SQLAlchemyError as exc:
        raise RuntimeError(
            "Database is unavailable or migrations have not been applied: "
            f"{redact_sensitive_text(str(exc))}"
        ) from exc

    if version != expected_head:
        raise RuntimeError(
            f"Database alembic_version {version!r} does not match head {expected_head!r}."
        )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for backend release smoke checks."""
    parser = argparse.ArgumentParser(description="Verify backend release readiness.")
    parser.add_argument(
        "--check-db",
        action="store_true",
        help="Also verify DATABASE_URL connectivity and alembic_version == head.",
    )
    parser.add_argument(
        "--require-production",
        action="store_true",
        help="Fail if APP_ENV is not production.",
    )
    args = parser.parse_args(argv)

    try:
        head = verify_single_alembic_head()
        get_settings.cache_clear()
        settings = get_settings()
        if args.require_production and not settings.is_production:
            raise RuntimeError(f"Expected APP_ENV=production, got {settings.app_env!r}.")
        if args.check_db:
            verify_database_at_head(head)
    except Exception as exc:
        print(
            f"Release smoke check failed: {redact_sensitive_text(str(exc))}",
            file=sys.stderr,
        )
        return 1

    print(f"Release smoke check passed: alembic_head={head}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
