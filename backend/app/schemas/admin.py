"""Admin API request and response schemas matching frontend/src/lib/api/admin.ts."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import Money


class AdminProductPayload(BaseModel):
    """Create product payload sent by admin UI."""

    name: str = Field(min_length=1, max_length=200)
    description: str = ""
    category_id: str = Field(min_length=1)
    unit: str = Field(min_length=1, max_length=120)
    price_minor: int = Field(ge=0)
    is_active: bool = True
    image_url: str | None = Field(default=None, max_length=500)


class AdminProductUpdatePayload(BaseModel):
    """Partial update product payload sent by admin UI."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    category_id: str | None = None
    unit: str | None = Field(default=None, min_length=1, max_length=120)
    price_minor: int | None = Field(default=None, ge=0)
    is_active: bool | None = None
    image_url: str | None = Field(default=None, max_length=500)


class AdminOrderStatusPayload(BaseModel):
    """Admin order status transition payload."""

    status: str = Field(min_length=1, max_length=32)
    reason: str | None = Field(default=None, max_length=500)


class AdminCodCapturePayload(BaseModel):
    """Optional reason payload for COD payment capture."""

    reason: str | None = Field(default=None, max_length=255)


class AdminCustomerSummary(BaseModel):
    """Customer summary DTO for admin customer directory."""

    id: str
    name: str
    phone: str
    email: str | None = None
    status: str
    created_at: datetime


class AdminReportSummary(BaseModel):
    """Admin dashboard summary KPIs."""

    total_orders: int
    total_revenue: Money
    pending_orders: int
    active_products: int
    total_customers: int
