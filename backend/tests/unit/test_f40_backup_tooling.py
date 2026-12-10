"""Unit tests for F40 PostgreSQL backup, checksum, restore safety, and retention tooling."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[3]


def _load_backup_restore_module():
    spec = importlib.util.spec_from_file_location(
        "backup_restore",
        ROOT_DIR / "infra" / "scripts" / "backup_restore.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["backup_restore"] = module
    spec.loader.exec_module(module)
    return module


def test_checksum_write_and_verify_roundtrip(tmp_path: Path) -> None:
    mod = _load_backup_restore_module()
    dump_file = tmp_path / "annapurna_dev_20261210T120000Z.dump"
    dump_file.write_bytes(b"PGDMP-custom-archive-payload")

    checksum_path, digest = mod.write_checksum_file(dump_file)
    assert checksum_path == Path(f"{dump_file}.sha256")
    assert checksum_path.read_text(encoding="utf-8") == f"{digest}  {dump_file.name}\n"

    verified = mod.verify_checksum_file(dump_file)
    assert verified == digest
    assert mod.main(["verify", str(dump_file)]) == 0


def test_checksum_verify_detects_corruption_and_invalid_sidecar(tmp_path: Path) -> None:
    mod = _load_backup_restore_module()
    dump_file = tmp_path / "sample.dump"
    dump_file.write_bytes(b"original-bytes")
    checksum_path, _ = mod.write_checksum_file(dump_file)

    # Corrupt payload
    dump_file.write_bytes(b"tampered-bytes")
    with pytest.raises(RuntimeError, match="Checksum mismatch"):
        mod.verify_checksum_file(dump_file)
    assert mod.main(["verify", str(dump_file)]) == 1

    # Malformed checksum file
    checksum_path.write_text("not-a-sha256  sample.dump\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Invalid SHA-256 digest"):
        mod.verify_checksum_file(dump_file)

    # Empty checksum file
    checksum_path.write_text("", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Checksum file is empty"):
        mod.verify_checksum_file(dump_file)

    # Missing checksum file
    checksum_path.unlink()
    with pytest.raises(FileNotFoundError, match="Checksum file not found"):
        mod.verify_checksum_file(dump_file)


def test_create_backup_normalizes_url_strips_cli_password_and_writes_sha256(
    monkeypatch,
    tmp_path: Path,
) -> None:
    mod = _load_backup_restore_module()
    monkeypatch.setattr(mod.shutil, "which", lambda tool: f"/usr/bin/{tool}")

    captured: dict[str, object] = {}

    def fake_run(cmd, *, env, capture_output, text, check):
        captured["cmd"] = cmd
        captured["pgpassword"] = env.get("PGPASSWORD")
        out_idx = cmd.index("-f") + 1
        Path(cmd[out_idx]).write_bytes(b"fake-pgdump-fc-data")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(mod.subprocess, "run", fake_run)

    result = mod.create_backup(
        database_url="postgresql+psycopg://annapurna_app:S3cr3t%40Pass@localhost:5432/annapurna_dev",
        output_dir=tmp_path,
    )

    assert result.backup_path.is_file()
    assert result.checksum_path.is_file()
    assert mod.verify_checksum_file(result.backup_path, result.checksum_path) == result.sha256

    cmd = captured["cmd"]
    assert isinstance(cmd, list)
    assert cmd[:3] == ["pg_dump", "-Fc", "--no-owner"]
    dbname_arg = cmd[cmd.index("--dbname") + 1]
    assert dbname_arg == "postgresql://annapurna_app@localhost:5432/annapurna_dev"
    assert "S3cr3t" not in " ".join(cmd)
    assert captured["pgpassword"] == "S3cr3t@Pass"


def test_create_backup_redacts_secrets_and_cleans_partial_file_on_failure(
    monkeypatch,
    tmp_path: Path,
) -> None:
    mod = _load_backup_restore_module()
    monkeypatch.setattr(mod.shutil, "which", lambda tool: f"/usr/bin/{tool}")

    secret_pw = "SuperSecret!99"
    target_file = tmp_path / "failed.dump"

    def fake_run(cmd, *, env, capture_output, text, check):
        target_file.write_bytes(b"partial")
        return subprocess.CompletedProcess(
            cmd,
            1,
            stdout="",
            stderr=f"pg_dump: connection failed for postgresql://app:{secret_pw}@localhost:5432/db",
        )

    monkeypatch.setattr(mod.subprocess, "run", fake_run)

    with pytest.raises(RuntimeError) as exc_info:
        mod.create_backup(
            database_url=f"postgresql+psycopg://app:{secret_pw}@localhost:5432/annapurna_dev",
            output_file=target_file,
        )

    msg = str(exc_info.value)
    assert secret_pw not in msg
    assert "***" in msg
    assert not target_file.exists()


@pytest.mark.parametrize(
    ("app_env", "database_url", "expected_fragment"),
    [
        (
            "production",
            "postgresql+psycopg://app:pw@localhost:5432/annapurna_prod",
            "--confirm-production",
        ),
        (
            "PRODUCTION",
            "postgresql+psycopg://app:pw@127.0.0.1:5432/annapurna_prod",
            "--confirm-production",
        ),
        (
            "development",
            "postgresql+psycopg://app:pw@db.internal:5432/annapurna_dev",
            "--confirm-non-local",
        ),
        (
            "staging",
            "postgresql+psycopg://app:pw@203.0.113.10:5432/annapurna_staging",
            "--confirm-non-local",
        ),
        ("development", None, "DATABASE_URL is missing"),
        ("development", "not-a-url", "valid PostgreSQL URL"),
        ("development", "sqlite:///local.db", "valid PostgreSQL URL"),
    ],
)
def test_restore_refuses_production_non_local_or_invalid_target(
    monkeypatch,
    tmp_path: Path,
    capsys,
    app_env: str | None,
    database_url: str | None,
    expected_fragment: str,
) -> None:
    mod = _load_backup_restore_module()
    dump_file = tmp_path / "valid.dump"
    dump_file.write_bytes(b"dump-content")
    mod.write_checksum_file(dump_file)

    called: list[list[str]] = []
    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **kw: called.append(a[0]))
    monkeypatch.setattr(mod, "_read_backend_dotenv", lambda: {})
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    argv = ["restore", str(dump_file)]
    if app_env is not None:
        argv.extend(["--app-env", app_env])
    if database_url is not None:
        argv.extend(["--database-url", database_url])

    rc = mod.main(argv)
    assert rc == 1
    assert called == []
    err = capsys.readouterr().err
    assert expected_fragment in err
    assert "pw" not in err


def test_restore_production_non_local_requires_both_confirm_flags(
    monkeypatch,
    tmp_path: Path,
) -> None:
    mod = _load_backup_restore_module()
    dump_file = tmp_path / "valid.dump"
    dump_file.write_bytes(b"dump-content")
    mod.write_checksum_file(dump_file)

    monkeypatch.setattr(mod.shutil, "which", lambda tool: f"/usr/bin/{tool}")
    monkeypatch.setattr(
        mod.subprocess,
        "run",
        lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, stdout="", stderr=""),
    )

    url = "postgresql+psycopg://app:ProdSecret!@db.prod.internal:5432/annapurna_prod"

    # Only --confirm-production is not enough for non-local host
    with pytest.raises(RuntimeError, match="--confirm-non-local"):
        mod.restore_backup(
            backup_path=dump_file,
            app_env="production",
            database_url=url,
            confirm_production=True,
            confirm_non_local=False,
        )

    # Only --confirm-non-local is not enough for APP_ENV=production
    with pytest.raises(RuntimeError, match="--confirm-production"):
        mod.restore_backup(
            backup_path=dump_file,
            app_env="production",
            database_url=url,
            confirm_production=False,
            confirm_non_local=True,
        )

    # Both flags allow restore
    target = mod.restore_backup(
        backup_path=dump_file,
        app_env="production",
        database_url=url,
        confirm_production=True,
        confirm_non_local=True,
    )
    assert target.hostname == "db.prod.internal"
    assert "ProdSecret!" not in target.redacted_url


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "[::1]"])
def test_restore_allows_local_hosts_in_non_production_and_redacts_errors(
    monkeypatch,
    tmp_path: Path,
    host: str,
) -> None:
    mod = _load_backup_restore_module()
    dump_file = tmp_path / "local.dump"
    dump_file.write_bytes(b"dump-content")
    mod.write_checksum_file(dump_file)

    monkeypatch.setattr(mod.shutil, "which", lambda tool: f"/usr/bin/{tool}")

    secret_raw = "LocalRestoreSecret#42"
    secret_url = "LocalRestoreSecret%2342"

    def fake_fail(cmd, *, env, capture_output, text, check):
        return subprocess.CompletedProcess(
            cmd,
            1,
            stdout="",
            stderr=f"pg_restore error with password {secret_raw}",
        )

    monkeypatch.setattr(mod.subprocess, "run", fake_fail)

    with pytest.raises(RuntimeError) as exc_info:
        mod.restore_backup(
            backup_path=dump_file,
            app_env="development",
            database_url=f"postgresql+psycopg://app:{secret_url}@{host}:5432/annapurna_dev",
        )

    assert secret_raw not in str(exc_info.value)
    assert secret_url not in str(exc_info.value)
    assert "***" in str(exc_info.value)


def test_prune_backups_keep_latest_max_age_and_dry_run(tmp_path: Path) -> None:
    mod = _load_backup_restore_module()
    now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)

    # Create 4 backups at ages: 1d, 3d, 10d, 40d + an unrelated file
    ages_days = [1, 3, 10, 40]
    dumps: list[Path] = []
    for idx, age in enumerate(ages_days):
        dump = tmp_path / f"annapurna_dev_{idx}.dump"
        dump.write_bytes(b"dump")
        sidecar, _ = mod.write_checksum_file(dump)
        ts = (now - timedelta(days=age)).timestamp()
        os.utime(dump, (ts, ts))
        os.utime(sidecar, (ts, ts))
        dumps.append(dump)

    unrelated = tmp_path / "notes.txt"
    unrelated.write_text("keep me", encoding="utf-8")

    # Dry run: keep_latest=3, max_age_days=15 -> 40d (index 3) would be pruned
    dry = mod.prune_backups(tmp_path, keep_latest=3, max_age_days=15, dry_run=True, now=now)
    assert dry.dry_run is True
    assert len(dry.kept) == 3
    assert dry.pruned == (dumps[3],)
    assert dumps[3].exists()
    assert Path(f"{dumps[3]}.sha256").exists()

    # Real run: keep_latest=2, max_age_days=7 -> 10d and 40d pruned
    real = mod.prune_backups(tmp_path, keep_latest=2, max_age_days=7, dry_run=False, now=now)
    assert real.dry_run is False
    assert set(real.kept) == {dumps[0], dumps[1]}
    assert set(real.pruned) == {dumps[2], dumps[3]}
    assert dumps[0].exists() and Path(f"{dumps[0]}.sha256").exists()
    assert dumps[1].exists() and Path(f"{dumps[1]}.sha256").exists()
    assert not dumps[2].exists() and not Path(f"{dumps[2]}.sha256").exists()
    assert not dumps[3].exists() and not Path(f"{dumps[3]}.sha256").exists()
    assert unrelated.exists()


def test_prune_argument_validation_and_missing_dir(tmp_path: Path, capsys) -> None:
    mod = _load_backup_restore_module()

    with pytest.raises(ValueError, match="keep_latest must be >= 1"):
        mod.prune_backups(tmp_path, keep_latest=0)

    with pytest.raises(ValueError, match="max_age_days must be >= 0"):
        mod.prune_backups(tmp_path, keep_latest=1, max_age_days=-1)

    assert mod.main(["prune", "--backup-dir", str(tmp_path), "--keep-latest", "0"]) == 1
    assert "keep_latest must be >= 1" in capsys.readouterr().err

    missing_dir = tmp_path / "does_not_exist"
    res = mod.prune_backups(missing_dir, keep_latest=5)
    assert res.kept == ()
    assert res.pruned == ()
