"""Unit tests for F42 release smoke check script."""

from __future__ import annotations

import pytest

from scripts import release_smoke_check


def test_verify_single_alembic_head_returns_head() -> None:
    head = release_smoke_check.verify_single_alembic_head()
    assert head == "0011_variant_compare_at_price"


def test_release_smoke_cli_passes_alembic_only(monkeypatch, capsys) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    rc = release_smoke_check.main([])
    assert rc == 0
    assert "0011_variant_compare_at_price" in capsys.readouterr().out


def test_release_smoke_cli_require_production_fails_in_dev(monkeypatch, capsys) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    rc = release_smoke_check.main(["--require-production"])
    assert rc == 1
    assert "Release smoke check failed" in capsys.readouterr().err


def test_verify_database_at_head_raises_on_mismatch(monkeypatch) -> None:
    class _FakeResult:
        def __init__(self, val):
            self._val = val

        def scalar_one(self):
            return self._val

    class _FakeConn:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, stmt):
            if "alembic_version" in str(stmt):
                return _FakeResult("0005_checkout_orders_payments_schema")
            return _FakeResult(1)

    class _FakeEngine:
        def connect(self):
            return _FakeConn()

    monkeypatch.setattr(release_smoke_check, "get_engine", lambda: _FakeEngine())
    with pytest.raises(RuntimeError, match="does not match head"):
        release_smoke_check.verify_database_at_head("0010_order_slot_snapshot")
