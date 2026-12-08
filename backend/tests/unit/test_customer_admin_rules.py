"""Unit tests for F22 customer administration rules, cursor validation, and transitions."""

from __future__ import annotations

import uuid

import pytest

from app.core.errors import ValidationDomainError
from app.repositories import customers as customers_repo
from app.services import customers as customers_service


class _DummySession:
    pass


def test_malformed_cursor_rejected() -> None:
    with pytest.raises(ValidationDomainError, match="cursor"):
        customers_repo._decode_cursor("invalid-cursor!!!")


def test_escape_like_escapes_wildcards() -> None:
    assert customers_repo._escape_like("a%b_c\\d") == "a\\%b\\_c\\\\d"


def test_update_customer_status_rejects_blank_reason() -> None:
    with pytest.raises(ValidationDomainError, match="reason"):
        customers_service.update_customer_status(
            _DummySession(),  # type: ignore[arg-type]
            customer_id=uuid.uuid4(),
            target_status="suspended",
            reason="   ",
            actor_user_id=uuid.uuid4(),
        )
