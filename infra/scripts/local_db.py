"""Cross-platform local PostgreSQL lifecycle CLI (db-up/migrate/health/reset/smoke)."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
INFRA_DIR = ROOT_DIR / "infra"
COMPOSE_FILE = INFRA_DIR / "docker-compose.yml"

_ALLOWED_RESET_ENVS = frozenset({"development", "dev", "local"})
_ALLOWED_RESET_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def _read_backend_dotenv() -> dict[str, str]:
    dotenv_path = BACKEND_DIR / ".env"
    if not dotenv_path.is_file():
        return {}
    values: dict[str, str] = {}
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip().strip('"').strip("'")
    return values


def validate_local_reset_target(
    *,
    app_env: str | None,
    database_url: str | None,
) -> None:
    """Fail closed unless APP_ENV is local/development and DATABASE_URL is local-only."""
    clean_env = (app_env or "").strip().lower()
    if not clean_env:
        raise RuntimeError("db-reset refused: APP_ENV must be explicitly set to development/local.")
    if clean_env not in _ALLOWED_RESET_ENVS:
        raise RuntimeError(
            f"db-reset refused: APP_ENV={app_env!r} is not an allowed local environment."
        )

    clean_url = (database_url or "").strip()
    if not clean_url:
        raise RuntimeError("db-reset refused: DATABASE_URL is missing.")

    try:
        parsed = urlparse(clean_url)
    except ValueError as exc:
        raise RuntimeError("db-reset refused: DATABASE_URL is unparseable.") from exc

    if not parsed.scheme.lower().startswith("postgresql") or not parsed.netloc:
        raise RuntimeError("db-reset refused: DATABASE_URL must be a valid PostgreSQL URL.")

    hostname = (parsed.hostname or "").lower()
    if hostname not in _ALLOWED_RESET_HOSTS:
        raise RuntimeError(
            f"db-reset refused: DATABASE_URL host {hostname!r} is not a local host "
            "(localhost, 127.0.0.1, ::1)."
        )


def _run(cmd: list[str], *, cwd: Path) -> int:
    proc = subprocess.run(cmd, cwd=str(cwd), check=False)
    return proc.returncode


def db_up() -> int:
    """Start persistent local PostgreSQL via Docker Compose."""
    if not shutil.which("docker"):
        print("Error: docker CLI not found on PATH.", file=sys.stderr)
        return 1
    env_file = INFRA_DIR / ".env"
    if not env_file.exists():
        print(
            "Error: infra/.env not found. Copy infra/.env.example to infra/.env first.",
            file=sys.stderr,
        )
        return 1
    return _run(
        [
            "docker",
            "compose",
            "-f",
            str(COMPOSE_FILE),
            "--env-file",
            str(env_file),
            "up",
            "-d",
            "--wait",
        ],
        cwd=ROOT_DIR,
    )


def db_migrate() -> int:
    """Apply all Alembic migrations to head."""
    return _run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND_DIR)


def db_health() -> int:
    """Verify Alembic single head, DB connectivity, and applied revision."""
    return _run(
        [sys.executable, "-m", "scripts.release_smoke_check", "--check-db"],
        cwd=BACKEND_DIR,
    )


def db_reset() -> int:
    """Clean-reset local database schema after strict local-only safety verification."""
    dotenv = _read_backend_dotenv()
    app_env = os.environ.get("APP_ENV") if "APP_ENV" in os.environ else dotenv.get("APP_ENV")
    database_url = (
        os.environ.get("DATABASE_URL")
        if "DATABASE_URL" in os.environ
        else dotenv.get("DATABASE_URL")
    )
    try:
        validate_local_reset_target(app_env=app_env, database_url=database_url)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    rc = _run([sys.executable, "-m", "alembic", "downgrade", "base"], cwd=BACKEND_DIR)
    if rc != 0:
        return rc
    return db_migrate()


def db_smoke() -> int:
    """Run release smoke check and representative live HTTP API checks."""
    rc = db_health()
    if rc != 0:
        return rc
    return _run(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests/integration/test_local_pg_foundation.py",
            "-q",
        ],
        cwd=BACKEND_DIR,
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for local PostgreSQL lifecycle commands."""
    parser = argparse.ArgumentParser(description="Annapurna local PostgreSQL workflow CLI.")
    parser.add_argument(
        "command",
        choices=("db-up", "db-migrate", "db-health", "db-reset", "db-smoke"),
    )
    args = parser.parse_args(argv)

    handlers = {
        "db-up": db_up,
        "db-migrate": db_migrate,
        "db-health": db_health,
        "db-reset": db_reset,
        "db-smoke": db_smoke,
    }
    return handlers[args.command]()


if __name__ == "__main__":
    raise SystemExit(main())
