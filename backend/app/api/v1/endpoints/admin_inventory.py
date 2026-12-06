"""Admin inventory inspection and adjustment endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.errors import ValidationDomainError
from app.db.session import get_db
from app.models.user import User
from app.schemas.inventory import (
    AdminInventoryAdjustmentPayload,
    AdminInventoryAdjustmentResponse,
    AdminInventoryItem,
)
from app.services import inventory as inventory_service

router = APIRouter(prefix="/admin/inventory", tags=["admin-inventory"])


@router.get("", response_model=list[AdminInventoryItem])
def get_admin_inventory(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> list[AdminInventoryItem]:
    """List all variant inventory balances for admin management."""
    return inventory_service.list_admin_inventory(db)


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
