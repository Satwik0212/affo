"""Admin inventory schemas matching frontend/src/lib/api/admin.ts."""

from datetime import datetime

from pydantic import BaseModel, Field


class AdminInventoryItem(BaseModel):
    """Stock level row for a product variant."""

    variant_id: str
    product_id: str
    product_name: str
    sku: str | None = None
    unit: str
    on_hand: int
    reserved: int
    available: int = 0


class AdminInventoryAdjustmentPayload(BaseModel):
    """Manual inventory stock adjustment request."""

    variant_id: str = Field(min_length=1)
    delta: int
    reason: str = Field(min_length=1, max_length=255)


class AdminInventoryAdjustmentResponse(BaseModel):
    """Result of an append-only inventory adjustment."""

    movement_id: str
    variant_id: str
    on_hand: int
    reserved: int
    available: int = 0


class AdminInventoryMovementItem(BaseModel):
    """Append-only inventory movement history entry for a product variant."""

    id: str
    variant_id: str
    movement_type: str
    delta_on_hand: int
    delta_reserved: int
    resulting_on_hand: int
    resulting_reserved: int
    reason: str
    actor_user_id: str | None = None
    reference_type: str | None = None
    reference_id: str | None = None
    created_at: datetime
