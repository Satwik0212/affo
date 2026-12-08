"""Unit tests for F20 inventory rules, validation, and error handling."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest

from app.core.errors import ConflictError, NotFoundError, ValidationDomainError
from app.repositories import inventory as inventory_repo
from app.services import inventory as inventory_service


class _DummySession:
    def add(self, _: object) -> None:
        return None

    def flush(self) -> None:
        return None


def test_adjust_inventory_rejects_zero_delta_and_blank_reason() -> None:
    session = _DummySession()
    variant_id = uuid.uuid4()
    actor_id = uuid.uuid4()

    with pytest.raises(ValidationDomainError, match="non-zero"):
        inventory_service.adjust_inventory(
            session,  # type: ignore[arg-type]
            variant_id=variant_id,
            delta=0,
            reason="Restock",
            actor_user_id=actor_id,
        )

    with pytest.raises(ValidationDomainError, match="reason"):
        inventory_service.adjust_inventory(
            session,  # type: ignore[arg-type]
            variant_id=variant_id,
            delta=5,
            reason="   ",
            actor_user_id=actor_id,
        )


def test_adjust_inventory_rejects_missing_variant(monkeypatch) -> None:
    session = _DummySession()
    monkeypatch.setattr(inventory_repo, "get_variant", lambda *_: None)

    with pytest.raises(NotFoundError):
        inventory_service.adjust_inventory(
            session,  # type: ignore[arg-type]
            variant_id=uuid.uuid4(),
            delta=5,
            reason="Restock",
            actor_user_id=uuid.uuid4(),
        )


def test_adjust_inventory_rejects_negative_and_below_reserved(monkeypatch) -> None:
    session = _DummySession()
    variant_id = uuid.uuid4()
    actor_id = uuid.uuid4()

    monkeypatch.setattr(inventory_repo, "get_variant", lambda *_: SimpleNamespace(id=variant_id))
    monkeypatch.setattr(
        inventory_repo,
        "get_balance_for_update",
        lambda *_: SimpleNamespace(variant_id=variant_id, on_hand=10, reserved=6),
    )

    with pytest.raises(ConflictError, match="negative"):
        inventory_service.adjust_inventory(
            session,  # type: ignore[arg-type]
            variant_id=variant_id,
            delta=-11,
            reason="Shrinkage",
            actor_user_id=actor_id,
        )

    with pytest.raises(ConflictError, match="reserved"):
        inventory_service.adjust_inventory(
            session,  # type: ignore[arg-type]
            variant_id=variant_id,
            delta=-5,
            reason="Shrinkage",
            actor_user_id=actor_id,
        )


def test_list_admin_inventory_rejects_negative_threshold_and_bad_cursor() -> None:
    session = _DummySession()

    with pytest.raises(ValidationDomainError, match="threshold"):
        inventory_service.list_admin_inventory(
            session,  # type: ignore[arg-type]
            low_stock_only=True,
            low_stock_threshold=-1,
        )

    with pytest.raises(ValidationDomainError, match="cursor"):
        inventory_repo._decode_cursor("not-valid-base64!!!", expected_keys={"id"})
