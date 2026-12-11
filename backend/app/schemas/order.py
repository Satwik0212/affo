"""Order creation, history, detail, and cancellation schemas."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import Money


class CreateOrderRequest(BaseModel):
    """Order submission payload."""

    address_id: str = Field(min_length=1)
    slot_id: str | None = None
    coupon_code: str | None = None
    payment_method: Literal["cod"]
    wallet_amount_minor: int | None = Field(default=None, ge=0)
    quote_id: str | None = None


class CancelOrderRequest(BaseModel):
    """Order cancellation request payload."""

    reason: str | None = Field(default=None, max_length=500)


class OrderLineItem(BaseModel):
    """Immutable line item snapshot inside an order."""

    variant_id: str
    name: str
    unit: str | None = None
    sku: str | None = None
    quantity: int
    unit_price: Money
    line_total: Money


class OrderStatusEventDTO(BaseModel):
    """Immutable order status transition event."""

    id: str
    from_status: str | None = None
    to_status: str
    reason: str | None = None
    created_at: datetime


class OrderSummary(BaseModel):
    """Summary DTO for customer order history."""

    id: str
    number: str
    status: str
    payment_status: str
    total: Money
    created_at: datetime


class OrderDetail(OrderSummary):
    """Detailed order DTO including line items, totals, address snapshot, and status events."""

    items: list[OrderLineItem]
    payment_method: str | None = None
    subtotal: Money | None = None
    discount: Money | None = None
    delivery_fee: Money | None = None
    tax: Money | None = None
    wallet_applied: Money | None = None
    amount_due: Money | None = None
    address_snapshot: dict[str, Any] | None = None
    slot_id: str | None = None
    slot_snapshot: dict[str, Any] | None = None
    cancellation_reason: str | None = None
    status_events: list[OrderStatusEventDTO] = Field(default_factory=list)
    payment_action: dict[str, Any] | None = None
