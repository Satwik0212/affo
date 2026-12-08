"""Admin inventory inspection, movement history, and adjustment endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.errors import ValidationDomainError
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedList
from app.schemas.inventory import (
    AdminInventoryAdjustmentPayload,
    AdminInventoryAdjustmentResponse,
    AdminInventoryItem,
    AdminInventoryMovementItem,
)
from app.services import inventory as inventory_service

router = APIRouter(prefix="/admin/inventory", tags=["admin-inventory"])


@router.get("", response_model=PaginatedList[AdminInventoryItem])
def get_admin_inventory(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    low_stock: bool = Query(default=False),
    threshold: int = Query(default=inventory_service.DEFAULT_LOW_STOCK_THRESHOLD, ge=0, le=1000),
    cursor: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
) -> PaginatedList[AdminInventoryItem]:
    """List paginated variant inventory balances with optional low-stock filtering."""
    return inventory_service.list_admin_inventory(
        db,
        low_stock_only=low_stock,
        low_stock_threshold=threshold,
        cursor=cursor,
        limit=limit,
    )


@router.get(
    "/{variant_id}/movements",
    response_model=PaginatedList[AdminInventoryMovementItem],
)
def get_admin_inventory_movements(
    variant_id: str,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    cursor: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
) -> PaginatedList[AdminInventoryMovementItem]:
    """List paginated append-only inventory movements for a product variant."""
    try:
        parsed_variant_id = uuid.UUID(variant_id)
    except ValueError as exc:
        raise ValidationDomainError(
            "Invalid variant_id.",
            fields=[{"field": "variant_id", "message": "Must be a valid UUID."}],
        ) from exc

    return inventory_service.list_variant_movements(
        db,
        variant_id=parsed_variant_id,
        cursor=cursor,
        limit=limit,
    )


@router.post("/adjustments", response_model=AdminInventoryAdjustmentResponse)
def adjust_admin_inventory(
    payload: AdminInventoryAdjustmentPayload,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminInventoryAdjustmentResponse:
    """Atomically adjust stock and record an append-only InventoryMovement."""
    try:
        parsed_variant_id = uuid.UUID(payload.variant_id)
    except ValueError as exc:
        raise ValidationDomainError(
            "Invalid variant_id.",
            fields=[{"field": "variant_id", "message": "Must be a valid UUID."}],
        ) from exc

    result = inventory_service.adjust_inventory(
        db,
        variant_id=parsed_variant_id,
        delta=payload.delta,
        reason=payload.reason,
        actor_user_id=admin_user.id,
    )
    db.commit()
    return result
