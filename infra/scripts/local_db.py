"""Cross-platform local PostgreSQL lifecycle CLI (db-up/migrate/health/reset/smoke)."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
INFRA_DIR = ROOT_DIR / "infra"
COMPOSE_FILE = INFRA_DIR / "docker-compose.yml"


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
    """Clean-reset local database schema (downgrade to base and re-upgrade to head)."""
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
