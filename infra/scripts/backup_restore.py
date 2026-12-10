"""Cross-platform PostgreSQL backup, checksum verification, restore, and retention CLI."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote, unquote, urlparse, urlunparse

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
INFRA_DIR = ROOT_DIR / "infra"
DEFAULT_BACKUP_DIR = INFRA_DIR / "backups"

_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
_SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_URL_CRED_RE = re.compile(
    r"(postgres(?:ql)?(?:\+[a-z0-9_]+)?://[^:/@\s]+:)[^@\s]+(@)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ParsedDatabaseTarget:
    """Validated PostgreSQL connection target with credential-safe representations."""

    normalized_url: str
    url_without_password: str
    redacted_url: str
    username: str | None
    password: str | None
    hostname: str
    port: int | None
    database: str


@dataclass(frozen=True)
class BackupResult:
    """Result of a completed PostgreSQL custom-format backup."""

    backup_path: Path
    checksum_path: Path
    sha256: str


@dataclass(frozen=True)
class PruneResult:
    """Result of a backup retention pruning pass."""

    kept: tuple[Path, ...]
    pruned: tuple[Path, ...]
    dry_run: bool


def _read_backend_dotenv() -> dict[str, str]:
    """Read key=value pairs from backend/.env if present (without mutating os.environ)."""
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


def _resolve_setting(explicit: str | None, env_key: str) -> str | None:
    """Resolve configuration from explicit CLI arg, environment variable, or backend/.env."""
    if explicit is not None and explicit.strip():
        return explicit.strip()
    if env_key in os.environ and os.environ[env_key].strip():
        return os.environ[env_key].strip()
    dotenv = _read_backend_dotenv()
    val = dotenv.get(env_key, "").strip()
    return val or None


def redact_secrets(text: str, secrets: Iterable[str | None] = ()) -> str:
    """Redact known secrets and PostgreSQL URL passwords from logs or error messages."""
    redacted = _URL_CRED_RE.sub(r"\1***\2", text)
    for secret in secrets:
        if not secret:
            continue
        redacted = redacted.replace(secret, "***")
        encoded = quote(secret, safe="")
        if encoded and encoded != secret:
            redacted = redacted.replace(encoded, "***")
    return redacted


def redact_database_url(database_url: str) -> str:
    """Return a PostgreSQL URL with any password replaced by '***'."""
    return _URL_CRED_RE.sub(r"\1***\2", database_url)


def _format_netloc(
    *,
    username: str | None,
    password: str | None,
    hostname: str,
    port: int | None,
) -> str:
    host_part = f"[{hostname}]" if ":" in hostname else hostname
    if port is not None:
        host_part = f"{host_part}:{port}"
    if username is not None:
        if password is not None:
            return f"{username}:{password}@{host_part}"
        return f"{username}@{host_part}"
    return host_part


def parse_postgres_url(database_url: str | None) -> ParsedDatabaseTarget:
    """Parse and validate a PostgreSQL connection URL, normalizing SQLAlchemy driver prefixes."""
    clean_url = (database_url or "").strip()
    if not clean_url:
        raise RuntimeError("Database operation refused: DATABASE_URL is missing.")

    try:
        parsed = urlparse(clean_url)
    except ValueError as exc:
        raise RuntimeError("Database operation refused: DATABASE_URL is unparseable.") from exc

    scheme_lower = parsed.scheme.lower()
    is_pg = scheme_lower == "postgres" or scheme_lower.startswith("postgresql")
    if not is_pg or not parsed.netloc:
        raise RuntimeError(
            "Database operation refused: DATABASE_URL must be a valid PostgreSQL URL."
        )

    hostname = (parsed.hostname or "").lower()
    if not hostname:
        raise RuntimeError("Database operation refused: DATABASE_URL is missing a hostname.")

    database = parsed.path.lstrip("/").strip()
    if not database:
        raise RuntimeError("Database operation refused: DATABASE_URL is missing a database name.")

    try:
        port = parsed.port
    except ValueError as exc:
        raise RuntimeError("Database operation refused: DATABASE_URL has an invalid port.") from exc

    username = parsed.username
    raw_password = parsed.password
    password = unquote(raw_password) if raw_password is not None else None

    normalized_netloc = _format_netloc(
        username=username,
        password=raw_password,
        hostname=hostname,
        port=port,
    )
    no_pw_netloc = _format_netloc(
        username=username,
        password=None,
        hostname=hostname,
        port=port,
    )
    redacted_netloc = _format_netloc(
        username=username,
        password="***" if raw_password is not None else None,
        hostname=hostname,
        port=port,
    )

    normalized_url = urlunparse(parsed._replace(scheme="postgresql", netloc=normalized_netloc))
    url_without_password = urlunparse(parsed._replace(scheme="postgresql", netloc=no_pw_netloc))
    redacted_url = urlunparse(parsed._replace(scheme="postgresql", netloc=redacted_netloc))

    return ParsedDatabaseTarget(
        normalized_url=normalized_url,
        url_without_password=url_without_password,
        redacted_url=redacted_url,
        username=unquote(username) if username is not None else None,
        password=password,
        hostname=hostname,
        port=port,
        database=database,
    )


def validate_restore_target(
    *,
    app_env: str | None,
    database_url: str | None,
    confirm_production: bool = False,
    confirm_non_local: bool = False,
) -> ParsedDatabaseTarget:
    """Fail closed against production or non-local restore targets unless explicitly confirmed."""
    target = parse_postgres_url(database_url)
    clean_env = (app_env or "").strip().lower()

    if clean_env == "production" and not confirm_production:
        raise RuntimeError(
            "restore refused: APP_ENV=production requires explicit --confirm-production."
        )

    if target.hostname not in _LOCAL_HOSTS and not confirm_non_local:
        raise RuntimeError(
            f"restore refused: target host {target.hostname!r} is not local "
            "(localhost, 127.0.0.1, ::1); pass --confirm-non-local to override."
        )

    return target


def compute_sha256(file_path: Path) -> str:
    """Compute the lowercase hex SHA-256 digest of a file."""
    if not file_path.is_file():
        raise FileNotFoundError(f"Backup file not found: {file_path}")
    digest = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def default_checksum_path(backup_path: Path) -> Path:
    """Return the default .sha256 sidecar path for a backup file."""
    return Path(f"{backup_path}.sha256")


def write_checksum_file(backup_path: Path, checksum_path: Path | None = None) -> tuple[Path, str]:
    """Write a standard sha256sum-compatible sidecar file for backup_path."""
    target_checksum_path = checksum_path or default_checksum_path(backup_path)
    sha256_hex = compute_sha256(backup_path)
    target_checksum_path.parent.mkdir(parents=True, exist_ok=True)
    target_checksum_path.write_text(f"{sha256_hex}  {backup_path.name}\n", encoding="utf-8")
    return target_checksum_path, sha256_hex


def verify_checksum_file(backup_path: Path, checksum_path: Path | None = None) -> str:
    """Verify backup_path against its .sha256 sidecar file and return the verified digest."""
    if not backup_path.is_file():
        raise FileNotFoundError(f"Backup file not found: {backup_path}")
    target_checksum_path = checksum_path or default_checksum_path(backup_path)
    if not target_checksum_path.is_file():
        raise FileNotFoundError(f"Checksum file not found: {target_checksum_path}")

    raw_line = target_checksum_path.read_text(encoding="utf-8").strip().splitlines()
    if not raw_line:
        raise RuntimeError(f"Checksum file is empty: {target_checksum_path}")

    parts = raw_line[0].strip().split()
    expected_digest = parts[0].lower() if parts else ""
    if not _SHA256_HEX_RE.match(expected_digest):
        raise RuntimeError(f"Invalid SHA-256 digest format in {target_checksum_path}")

    actual_digest = compute_sha256(backup_path)
    if not hmac.compare_digest(actual_digest, expected_digest):
        raise RuntimeError(
            f"Checksum mismatch for {backup_path.name}: "
            f"expected {expected_digest}, got {actual_digest}"
        )
    return actual_digest


def _run_pg_command(
    cmd: list[str],
    *,
    password: str | None,
) -> subprocess.CompletedProcess[str]:
    """Run a PostgreSQL CLI command with PGPASSWORD in env and redacted error reporting."""
    env = os.environ.copy()
    if password is not None:
        env["PGPASSWORD"] = password
    else:
        env.pop("PGPASSWORD", None)

    proc = subprocess.run(
        cmd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        detail = redact_secrets((proc.stderr or proc.stdout or "").strip(), (password,))
        tool_name = cmd[0]
        if detail:
            raise RuntimeError(f"{tool_name} failed with exit code {proc.returncode}: {detail}")
        raise RuntimeError(f"{tool_name} failed with exit code {proc.returncode}.")
    return proc


def build_backup_filename(database: str, *, timestamp: datetime | None = None) -> str:
    """Build a deterministic UTC-timestamped custom-format backup filename."""
    now = (timestamp or datetime.now(UTC)).astimezone(UTC)
    safe_db = re.sub(r"[^a-zA-Z0-9_-]+", "_", database).strip("_") or "postgres"
    return f"annapurna_{safe_db}_{now.strftime('%Y%m%dT%H%M%SZ')}.dump"


def create_backup(
    *,
    database_url: str | None,
    output_dir: Path = DEFAULT_BACKUP_DIR,
    output_file: Path | None = None,
) -> BackupResult:
    """Create a custom-format (-Fc) pg_dump backup and its .sha256 checksum file."""
    target = parse_postgres_url(database_url)
    if not shutil.which("pg_dump"):
        raise RuntimeError("pg_dump executable not found on PATH.")

    backup_path = output_file or (output_dir / build_backup_filename(target.database))
    backup_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "pg_dump",
        "-Fc",
        "--no-owner",
        "--no-acl",
        "-f",
        str(backup_path),
        "--dbname",
        target.url_without_password,
    ]
    try:
        _run_pg_command(cmd, password=target.password)
    except Exception:
        if backup_path.exists():
            backup_path.unlink(missing_ok=True)
        raise

    checksum_path, sha256_hex = write_checksum_file(backup_path)
    return BackupResult(
        backup_path=backup_path,
        checksum_path=checksum_path,
        sha256=sha256_hex,
    )


def restore_backup(
    *,
    backup_path: Path,
    app_env: str | None,
    database_url: str | None,
    checksum_path: Path | None = None,
    skip_checksum: bool = False,
    confirm_production: bool = False,
    confirm_non_local: bool = False,
) -> ParsedDatabaseTarget:
    """Restore a custom-format backup after checksum and fail-closed target validation."""
    if not backup_path.is_file():
        raise FileNotFoundError(f"Backup file not found: {backup_path}")

    if not skip_checksum:
        verify_checksum_file(backup_path, checksum_path)

    target = validate_restore_target(
        app_env=app_env,
        database_url=database_url,
        confirm_production=confirm_production,
        confirm_non_local=confirm_non_local,
    )

    if not shutil.which("pg_restore"):
        raise RuntimeError("pg_restore executable not found on PATH.")

    cmd = [
        "pg_restore",
        "--clean",
        "--if-exists",
        "--no-owner",
        "--no-acl",
        "--dbname",
        target.url_without_password,
        str(backup_path),
    ]
    _run_pg_command(cmd, password=target.password)
    return target


def prune_backups(
    backup_dir: Path,
    *,
    keep_latest: int = 7,
    max_age_days: int | None = None,
    dry_run: bool = False,
    now: datetime | None = None,
) -> PruneResult:
    """Prune .dump backups (and .sha256 sidecars) exceeding keep_latest or max_age_days."""
    if keep_latest < 1:
        raise ValueError("keep_latest must be >= 1.")
    if max_age_days is not None and max_age_days < 0:
        raise ValueError("max_age_days must be >= 0.")

    if not backup_dir.exists():
        return PruneResult(kept=(), pruned=(), dry_run=dry_run)

    dump_files = sorted(
        (p for p in backup_dir.iterdir() if p.is_file() and p.suffix == ".dump"),
        key=lambda p: (p.stat().st_mtime, p.name),
        reverse=True,
    )

    reference_time = (now or datetime.now(UTC)).astimezone(UTC)
    max_age = timedelta(days=max_age_days) if max_age_days is not None else None

    kept: list[Path] = []
    pruned: list[Path] = []

    for index, dump_path in enumerate(dump_files):
        mtime_utc = datetime.fromtimestamp(dump_path.stat().st_mtime, tz=UTC)
        age = reference_time - mtime_utc
        exceeds_count = index >= keep_latest
        exceeds_age = max_age is not None and age > max_age

        if exceeds_count or exceeds_age:
            pruned.append(dump_path)
            sidecar = default_checksum_path(dump_path)
            if not dry_run:
                dump_path.unlink(missing_ok=True)
                sidecar.unlink(missing_ok=True)
        else:
            kept.append(dump_path)

    return PruneResult(kept=tuple(kept), pruned=tuple(pruned), dry_run=dry_run)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Annapurna PostgreSQL backup, checksum verification, restore, and retention CLI."
        )
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    backup_parser = subparsers.add_parser(
        "backup",
        help="Create a custom-format (-Fc) pg_dump backup and SHA-256 checksum file.",
    )
    backup_parser.add_argument("--database-url", default=None, help="PostgreSQL connection URL.")
    backup_parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_BACKUP_DIR,
        help="Directory for generated backup files (default: infra/backups).",
    )
    backup_parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Explicit output .dump file path (overrides --output-dir filename).",
    )

    verify_parser = subparsers.add_parser(
        "verify",
        help="Verify a backup .dump file against its .sha256 sidecar checksum.",
    )
    verify_parser.add_argument("backup_file", type=Path, help="Path to the .dump backup file.")
    verify_parser.add_argument(
        "--checksum-file",
        type=Path,
        default=None,
        help="Optional explicit .sha256 checksum file path.",
    )

    restore_parser = subparsers.add_parser(
        "restore",
        help="Restore a custom-format backup into a target PostgreSQL database.",
    )
    restore_parser.add_argument("backup_file", type=Path, help="Path to the .dump backup file.")
    restore_parser.add_argument("--database-url", default=None, help="Target PostgreSQL URL.")
    restore_parser.add_argument("--app-env", default=None, help="Target APP_ENV override.")
    restore_parser.add_argument(
        "--checksum-file",
        type=Path,
        default=None,
        help="Optional explicit .sha256 checksum file path.",
    )
    restore_parser.add_argument(
        "--skip-checksum",
        action="store_true",
        help="Skip SHA-256 verification before restore (not recommended).",
    )
    restore_parser.add_argument(
        "--confirm-production",
        action="store_true",
        help="Explicitly confirm restore when APP_ENV=production.",
    )
    restore_parser.add_argument(
        "--confirm-non-local",
        action="store_true",
        help="Explicitly confirm restore against a non-local PostgreSQL host.",
    )

    prune_parser = subparsers.add_parser(
        "prune",
        help="Prune old .dump backups according to count and age retention rules.",
    )
    prune_parser.add_argument(
        "--backup-dir",
        type=Path,
        default=DEFAULT_BACKUP_DIR,
        help="Directory containing .dump backups (default: infra/backups).",
    )
    prune_parser.add_argument(
        "--keep-latest",
        type=int,
        default=7,
        help="Minimum number of latest backups to keep (default: 7).",
    )
    prune_parser.add_argument(
        "--max-age-days",
        type=int,
        default=None,
        help="Optional maximum age in days; older backups are pruned.",
    )
    prune_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report backups that would be pruned without deleting any files.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for PostgreSQL backup, verification, restore, and retention."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "backup":
            db_url = _resolve_setting(args.database_url, "DATABASE_URL")
            result = create_backup(
                database_url=db_url,
                output_dir=args.output_dir,
                output_file=args.output,
            )
            print(f"Backup created: {result.backup_path}")
            print(f"Checksum written: {result.checksum_path}")
            print(f"SHA-256: {result.sha256}")
            return 0

        if args.command == "verify":
            digest = verify_checksum_file(args.backup_file, args.checksum_file)
            print(f"Checksum verified ({args.backup_file.name}): {digest}")
            return 0

        if args.command == "restore":
            db_url = _resolve_setting(args.database_url, "DATABASE_URL")
            app_env = _resolve_setting(args.app_env, "APP_ENV")
            target = restore_backup(
                backup_path=args.backup_file,
                app_env=app_env,
                database_url=db_url,
                checksum_path=args.checksum_file,
                skip_checksum=args.skip_checksum,
                confirm_production=args.confirm_production,
                confirm_non_local=args.confirm_non_local,
            )
            print(f"Restore completed for target: {target.redacted_url}")
            return 0

        if args.command == "prune":
            result = prune_backups(
                args.backup_dir,
                keep_latest=args.keep_latest,
                max_age_days=args.max_age_days,
                dry_run=args.dry_run,
            )
            mode = "DRY-RUN" if result.dry_run else "PRUNED"
            print(
                f"{mode}: kept={len(result.kept)}, "
                f"pruned={len(result.pruned)} in {args.backup_dir}"
            )
            for path in result.pruned:
                print(f"  - {path}")
            return 0
    except (RuntimeError, ValueError, FileNotFoundError) as exc:
        print(f"Error: {redact_secrets(str(exc))}", file=sys.stderr)
        return 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
