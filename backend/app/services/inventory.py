"""Admin inventory query and append-only ledger adjustment service."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, ValidationDomainError
from app.models.inventory import InventoryBalance
from app.models.inventory_movement import InventoryMovement
from app.models.product import Product
from app.models.product_variant import ProductVariant
from app.schemas.inventory import (
    AdminInventoryAdjustmentResponse,
    AdminInventoryItem,
)


async def list_admin_inventory(session: AsyncSession) -> list[AdminInventoryItem]:
    """Return all product variants with current on_hand and reserved balances."""
    stmt = (
        select(ProductVariant, Product, InventoryBalance)
        .join(Product, ProductVariant.product_id == Product.id)
        .outerjoin(InventoryBalance, InventoryBalance.variant_id == ProductVariant.id)
        .order_by(Product.name.asc(), ProductVariant.sort_order.asc(), ProductVariant.id.asc())
    )
    rows = (await session.execute(stmt)).all()
    return [
        AdminInventoryItem(
            variant_id=str(variant.id),
            product_id=str(product.id),
            product_name=product.name,
            sku=variant.sku,
            unit=variant.unit,
            on_hand=balance.on_hand if balance is not None else 0,
            reserved=balance.reserved if balance is not None else 0,
        )
        for variant, product, balance in rows
    ]


def adjust_inventory(
    sync_db: Session,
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

    variant = sync_db.get(ProductVariant, variant_id)
    if variant is None:
        raise NotFoundError(f"Product variant {variant_id} was not found.")

    balance = sync_db.scalar(
        select(InventoryBalance)
        .where(InventoryBalance.variant_id == variant_id)
        .with_for_update()
    )
    if balance is None:
        balance = InventoryBalance(variant_id=variant_id, on_hand=0, reserved=0)
        sync_db.add(balance)
        sync_db.flush()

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
    sync_db.add(movement)
    sync_db.flush()

    return AdminInventoryAdjustmentResponse(
        movement_id=str(movement.id),
        variant_id=str(variant_id),
        on_hand=balance.on_hand,
        reserved=balance.reserved,
    )
