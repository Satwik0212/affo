"""Checkout quote schemas matching frontend/src/lib/api/orders.ts."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.common import Money


class QuoteRequest(BaseModel):
    """Checkout quote request payload."""

    address_id: str = Field(min_length=1)
    slot_id: str | None = None
    coupon_code: str | None = None
    wallet_amount_minor: int | None = Field(default=None, ge=0)


class QuoteLineItem(BaseModel):
    """Line item snapshot inside a checkout quote."""

    variant_id: str
    name: str
    quantity: int
    unit_price: Money
    line_total: Money


class QuoteResponse(BaseModel):
    """Advisory checkout quote response."""

    quote_id: str
    expires_at: datetime
    items: list[QuoteLineItem]
    subtotal: Money
    discount: Money
    delivery_fee: Money
    tax: Money
    total: Money
    wallet_applied: Money
    amount_due: Money
    issues: list[str]
    slot_id: str | None = None
    slot_snapshot: dict[str, Any] | None = None
