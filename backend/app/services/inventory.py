"""Admin inventory query and append-only ledger adjustment service."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, ValidationDomainError
from app.models.inventory import InventoryBalance
from app.models.inventory_movement import InventoryMovement
from app.repositories import inventory as inventory_repo
from app.schemas.common import PaginatedList
from app.schemas.inventory import (
    AdminInventoryAdjustmentResponse,
    AdminInventoryItem,
    AdminInventoryMovementItem,
)

DEFAULT_LOW_STOCK_THRESHOLD = 5


def list_admin_inventory(
    session: Session,
    *,
    low_stock_only: bool = False,
    low_stock_threshold: int = DEFAULT_LOW_STOCK_THRESHOLD,
    cursor: str | None = None,
    limit: int = 20,
) -> PaginatedList[AdminInventoryItem]:
    """Return paginated product variants with current on_hand, reserved, and available."""
    if low_stock_threshold < 0:
        raise ValidationDomainError(
            "Low-stock threshold must be non-negative.",
            fields=[{"field": "threshold", "message": "Must be >= 0."}],
        )

    rows, next_cursor = inventory_repo.list_admin_inventory(
        session,
        low_stock_only=low_stock_only,
        low_stock_threshold=low_stock_threshold,
        cursor=cursor,
        limit=limit,
    )
    items = []
    for variant, product, balance in rows:
        on_hand = balance.on_hand if balance is not None else 0
        reserved = balance.reserved if balance is not None else 0
        items.append(
            AdminInventoryItem(
                variant_id=str(variant.id),
                product_id=str(product.id),
                product_name=product.name,
                sku=variant.sku,
                unit=variant.unit,
                on_hand=on_hand,
                reserved=reserved,
                available=on_hand - reserved,
            )
        )
    return PaginatedList(
        items=items,
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )


def list_variant_movements(
    session: Session,
    *,
    variant_id: uuid.UUID,
    cursor: str | None = None,
    limit: int = 20,
) -> PaginatedList[AdminInventoryMovementItem]:
    """Return paginated append-only movement history for a product variant."""
    variant = inventory_repo.get_variant(session, variant_id)
    if variant is None:
        raise NotFoundError(f"Product variant {variant_id} was not found.")

    rows, next_cursor = inventory_repo.list_variant_movements(
        session,
        variant_id=variant_id,
        cursor=cursor,
        limit=limit,
    )
    items = [
        AdminInventoryMovementItem(
            id=str(m.id),
            variant_id=str(m.variant_id),
            movement_type=m.movement_type,
            delta_on_hand=m.delta_on_hand,
            delta_reserved=m.delta_reserved,
            resulting_on_hand=m.resulting_on_hand,
            resulting_reserved=m.resulting_reserved,
            reason=m.reason,
            actor_user_id=str(m.actor_user_id) if m.actor_user_id is not None else None,
            reference_type=m.reference_type,
            reference_id=str(m.reference_id) if m.reference_id is not None else None,
            created_at=m.created_at,
        )
        for m in rows
    ]
    return PaginatedList(
        items=items,
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )


def adjust_inventory(
    session: Session,
    *,
    variant_id: uuid.UUID,
    delta: int,
    reason: str,
    actor_user_id: uuid.UUID,
) -> AdminInventoryAdjustmentResponse:
    """Atomically adjust on_hand stock and append an InventoryMovement ledger row."""
    if delta == 0:
        raise ValidationDomainError(
            "Adjustment delta must be non-zero.",
            fields=[{"field": "delta", "message": "Must be non-zero."}],
        )

    clean_reason = reason.strip()
    if not clean_reason:
        raise ValidationDomainError(
            "Adjustment reason is required.",
            fields=[{"field": "reason", "message": "Reason cannot be blank."}],
        )

    variant = inventory_repo.get_variant(session, variant_id)
    if variant is None:
        raise NotFoundError(f"Product variant {variant_id} was not found.")

    balance = inventory_repo.get_balance_for_update(session, variant_id)
    if balance is None:
        balance = InventoryBalance(variant_id=variant_id, on_hand=0, reserved=0)
        session.add(balance)
        session.flush()

    new_on_hand = balance.on_hand + delta
    if new_on_hand < 0:
        raise ConflictError("Inventory on_hand cannot become negative.")
    if new_on_hand < balance.reserved:
        raise ConflictError("Inventory on_hand cannot be reduced below reserved stock.")

    balance.on_hand = new_on_hand
    movement = InventoryMovement(
        variant_id=variant_id,
        movement_type="admin_adjustment",
        delta_on_hand=delta,
        delta_reserved=0,
        resulting_on_hand=new_on_hand,
        resulting_reserved=balance.reserved,
        reason=clean_reason[:255],
        actor_user_id=actor_user_id,
        reference_type="admin_adjustment",
        reference_id=None,
    )
    session.add(movement)
    session.flush()

    return AdminInventoryAdjustmentResponse(
        movement_id=str(movement.id),
        variant_id=str(variant_id),
        on_hand=balance.on_hand,
        reserved=balance.reserved,
        available=balance.on_hand - balance.reserved,
    )
