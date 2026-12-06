"""Shopping cart schemas matching frontend/src/lib/api/orders.ts."""

from pydantic import BaseModel, Field

from app.schemas.common import Money


class CartItemUpsertRequest(BaseModel):
    """Idempotent set-quantity request body for a cart line."""

    quantity: int = Field(ge=1, le=100)


class CartLine(BaseModel):
    """Single line item in the authenticated customer's cart."""

    variant_id: str
    quantity: int
    display_price: Money | None = None


class CartResponse(BaseModel):
    """Full shopping cart response."""

    items: list[CartLine]
