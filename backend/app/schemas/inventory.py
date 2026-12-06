"""Admin inventory schemas matching frontend/src/lib/api/admin.ts."""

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
