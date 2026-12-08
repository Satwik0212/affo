"""Unit tests for owner provisioning validation and admin authorization dependencies."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.api.dependencies import require_admin
from app.core.errors import AuthorizationError
from scripts.create_owner import _validate_owner_inputs
from scripts.create_owner import main as create_owner_main


def test_validate_owner_inputs_rejects_invalid_values() -> None:
    with pytest.raises(ValueError, match="name"):
        _validate_owner_inputs(
            name="   ",
            phone="+919900000001",
            password="StrongPassword123",
            email="owner@example.com",
        )

    with pytest.raises(ValueError, match="phone"):
        _validate_owner_inputs(
            name="Owner",
            phone="123",
            password="StrongPassword123",
            email="owner@example.com",
        )

    with pytest.raises(ValueError, match="password"):
        _validate_owner_inputs(
            name="Owner",
            phone="+919900000001",
            password="short",
            email="owner@example.com",
        )

    with pytest.raises(ValueError, match="password"):
        _validate_owner_inputs(
            name="Owner",
            phone="+919900000001",
            password="        ",
            email="owner@example.com",
        )

    with pytest.raises(ValueError, match="email"):
        _validate_owner_inputs(
            name="Owner",
            phone="+919900000001",
            password="StrongPassword123",
            email="not-an-email",
        )


def test_validate_owner_inputs_normalizes_fields() -> None:
    name, phone, email = _validate_owner_inputs(
        name="  Annapurna Owner  ",
        phone="  +919900000001 ",
        password="StrongPassword123",
        email="  Owner@Example.COM ",
    )
    assert name == "Annapurna Owner"
    assert phone == "+919900000001"
    assert email == "owner@example.com"


def test_create_owner_cli_fails_without_required_inputs(monkeypatch, capsys) -> None:
    monkeypatch.delenv("OWNER_NAME", raising=False)
    monkeypatch.delenv("OWNER_PHONE", raising=False)
    monkeypatch.delenv("OWNER_EMAIL", raising=False)
    monkeypatch.delenv("OWNER_PASSWORD", raising=False)

    exit_code = create_owner_main([])
    assert exit_code == 1
    captured = capsys.readouterr()
    assert "Error:" in captured.err


def test_require_admin_enforces_active_admin_role() -> None:
    now = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
    admin = SimpleNamespace(
        id=uuid.uuid4(),
        name="Owner",
        phone="+919900000001",
        email="owner@example.com",
        role="admin",
        status="active",
        created_at=now,
    )
    assert require_admin(admin) is admin

    customer = SimpleNamespace(**{**admin.__dict__, "role": "customer"})
    with pytest.raises(AuthorizationError) as exc_info:
        require_admin(customer)
    assert exc_info.value.status_code == 403

    suspended_admin = SimpleNamespace(**{**admin.__dict__, "status": "suspended"})
    with pytest.raises(AuthorizationError) as exc_info_suspended:
        require_admin(suspended_admin)
    assert exc_info_suspended.value.status_code == 403
