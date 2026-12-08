"""Shopping cart schemas matching frontend/src/lib/api/orders.ts."""

from pydantic import BaseModel, Field

from app.schemas.common import Money


class CartItemUpsertRequest(BaseModel):
    """Idempotent set-quantity request body for a cart line."""

    quantity: int = Field(ge=1, le=99)


class CartLine(BaseModel):
    """Single line item in the authenticated customer's cart."""

    variant_id: str
    quantity: int
    display_price: Money | None = None
    product_id: str | None = None
    product_name: str | None = None
    product_slug: str | None = None
    variant_label: str | None = None
    unit: str | None = None
    image_url: str | None = None
    available: bool = True
    unavailable_reason: str | None = None


class CartResponse(BaseModel):
    """Full shopping cart response."""

    items: list[CartLine]
