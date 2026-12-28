"""Order creation, history, detail, payment proof, and cancellation schemas."""

import re
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import Money
from app.schemas.settings import validate_https_media_url

_UTR_PATTERN = re.compile(r"^[0-9]{12}$")


class CreateOrderRequest(BaseModel):
    """Order submission payload."""

    address_id: str = Field(min_length=1)
    slot_id: str | None = None
    coupon_code: str | None = None
    payment_method: Literal["cod", "upi_qr"]
    wallet_amount_minor: int | None = Field(default=None, ge=0)
    quote_id: str | None = None


class SubmitUpiProofRequest(BaseModel):
    """Customer payment proof submission payload (12-digit UTR and/or screenshot URL)."""

    upi_utr: str | None = None
    upi_screenshot_url: str | None = None

    @field_validator("upi_utr")
    @classmethod
    def validate_utr(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            return None
        if not _UTR_PATTERN.fullmatch(stripped):
            raise ValueError("upi_utr must be a 12-digit numeric UTR.")
        return stripped

    @field_validator("upi_screenshot_url")
    @classmethod
    def validate_screenshot_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            return None
        return validate_https_media_url(stripped, field_name="upi_screenshot_url")

    @model_validator(mode="after")
    def require_at_least_one_proof(self) -> "SubmitUpiProofRequest":
        if self.upi_utr is None and self.upi_screenshot_url is None:
            raise ValueError("Provide either a 12-digit UTR or a payment screenshot.")
        return self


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
    payment_method: str | None = None
    proof_submitted_at: datetime | None = None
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
    reservation_expires_at: datetime | None = None
    upi_utr: str | None = None
    upi_screenshot_url: str | None = None
    proof_submitted_at: datetime | None = None
    status_events: list[OrderStatusEventDTO] = Field(default_factory=list)
    payment_action: dict[str, Any] | None = None
