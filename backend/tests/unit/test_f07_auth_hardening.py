"""Unit tests for F07 phone normalization and registration input validation."""

from __future__ import annotations

import pytest

from app.core.errors import ValidationDomainError
from app.schemas.auth import RegisterRequest
from app.services import auth as auth_service
from app.services.auth import normalize_phone


def test_normalize_phone_variants() -> None:
    assert normalize_phone("9876543210") == "+919876543210"
    assert normalize_phone("09876543210") == "+919876543210"
    assert normalize_phone("+91 98765-43210") == "+919876543210"
    assert normalize_phone("0091 98765 43210") == "+919876543210"
    assert normalize_phone("919876543210") == "+919876543210"


def test_normalize_phone_rejects_invalid_values() -> None:
    for bad in ("   ", "abc-def-1234", "12345", "+0123456789"):
        with pytest.raises(ValidationDomainError):
            normalize_phone(bad)


def test_register_user_rejects_whitespace_only_password() -> None:
    payload = RegisterRequest(
        name="Asha Rao",
        phone="9876543210",
        password="        ",
    )
    with pytest.raises(ValidationDomainError, match="Password"):
        auth_service.register_user(object(), payload)  # type: ignore[arg-type]
