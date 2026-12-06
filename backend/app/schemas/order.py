"""Order creation, history, detail, and cancellation schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.common import Money


class CreateOrderRequest(BaseModel):
    """Order submission payload."""

    address_id: str = Field(min_length=1)
    slot_id: str | None = None
    coupon_code: str | None = None
    payment_method: str = Field(min_length=1, max_length=32)
    wallet_amount_minor: int | None = Field(default=None, ge=0)
    quote_id: str | None = None


class CancelOrderRequest(BaseModel):
    """Order cancellation request payload."""

    reason: str | None = Field(default=None, max_length=500)


class OrderLineItem(BaseModel):
    """Immutable line item snapshot inside an order."""

    variant_id: str
    name: str
    quantity: int
    unit_price: Money
    line_total: Money


class OrderSummary(BaseModel):
    """Summary DTO for customer order history."""

    id: str
    number: str
    status: str
    payment_status: str
    total: Money
    created_at: datetime


class OrderDetail(OrderSummary):
    """Detailed order DTO including line items."""

    items: list[OrderLineItem]
    payment_action: dict[str, Any] | None = None
