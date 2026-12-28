"""Admin API request and response schemas matching frontend/src/lib/api/admin.ts."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.catalogue import CatalogueCategory, CatalogueImage
from app.schemas.common import Money


class AdminCategoryPayload(BaseModel):
    """Create category payload sent by admin UI."""

    name: str = Field(min_length=1, max_length=120)
    sort_order: int = Field(default=0, ge=0)
    is_active: bool = True


class AdminProductPayload(BaseModel):
    """Create product payload sent by admin UI."""

    name: str = Field(min_length=1, max_length=200)
    description: str = ""
    category_id: str = Field(min_length=1)
    unit: str = Field(min_length=1, max_length=120)
    price_minor: int = Field(ge=0)
    compare_at_price_minor: int | None = Field(default=None, ge=0)
    is_active: bool = True
    image_url: str | None = Field(default=None, max_length=500)


class AdminProductUpdatePayload(BaseModel):
    """Partial update product payload sent by admin UI."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    category_id: str | None = None
    unit: str | None = Field(default=None, min_length=1, max_length=120)
    price_minor: int | None = Field(default=None, ge=0)
    compare_at_price_minor: int | None = Field(default=None, ge=0)
    is_active: bool | None = None
    image_url: str | None = Field(default=None, max_length=500)


class AdminOrderStatusPayload(BaseModel):
    """Admin order status transition payload."""

    status: str = Field(min_length=1, max_length=32)
    reason: str | None = Field(default=None, max_length=500)


class AdminCodCapturePayload(BaseModel):
    """Optional reason payload for COD payment capture."""

    reason: str | None = Field(default=None, max_length=255)


class AdminCodRefusalPayload(BaseModel):
    """Optional reason payload for COD payment refusal."""

    reason: str | None = Field(default=None, max_length=500)


class AdminUpiActionPayload(BaseModel):
    """Optional reason payload for admin UPI payment confirmation or rejection."""

    reason: str | None = Field(default=None, max_length=500)


class AdminImageKitAuthRequest(BaseModel):
    """Optional purpose selector for admin ImageKit signed upload authorization."""

    purpose: Literal["product", "payment_qr"] = "product"


class AdminCustomerSummary(BaseModel):
    """Customer summary DTO for admin customer directory."""

    id: str
    name: str
    phone: str
    email: str | None = None
    status: str
    created_at: datetime


class AdminDeletionRequestSummary(BaseModel):
    """Safe deletion request summary for customer administration."""

    id: str
    status: str
    submitted_at: datetime
    resolved_at: datetime | None = None


class AdminCustomerDetail(BaseModel):
    """Detailed customer DTO with intentional safe fields only (never secrets)."""

    id: str
    name: str
    phone: str
    email: str | None = None
    status: str
    phone_verified_at: datetime | None = None
    email_verified_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    order_count: int
    deletion_requests: list[AdminDeletionRequestSummary]


class AdminCustomerStatusPayload(BaseModel):
    """Admin customer status transition payload (active <-> suspended)."""

    status: Literal["active", "suspended"]
    reason: str = Field(min_length=1, max_length=500)
    expected_updated_at: datetime | None = None


class AdminDeletionRequestResolvePayload(BaseModel):
    """Admin deletion request resolution payload (approve or reject)."""

    action: Literal["approve", "reject"]
    reason: str | None = Field(default=None, max_length=500)


class AdminReportSummary(BaseModel):
    """Admin dashboard summary KPIs.

    Note: ``net_revenue`` currently equals ``collected_revenue`` because a
    ``refunds`` table is not yet present in the database schema.
    """

    total_orders: int
    total_revenue: Money
    gross_revenue: Money
    collected_revenue: Money
    net_revenue: Money
    refunds_represented: bool = False
    pending_orders: int
    active_products: int
    total_customers: int
    timezone: str = "Asia/Kolkata"
    start_date: date | None = None
    end_date: date | None = None
    all_time: bool = False


class AdminRevenueTrendPoint(BaseModel):
    """Single IST-bucketed revenue and order count data point."""

    bucket_start: date
    label: str
    order_count: int
    gross_revenue: Money
    collected_revenue: Money
    net_revenue: Money


class AdminRevenueTrendsResponse(BaseModel):
    """Time-series revenue trend report in Asia/Kolkata."""

    granularity: Literal["daily", "weekly", "monthly"]
    timezone: str = "Asia/Kolkata"
    start_date: date | None = None
    end_date: date | None = None
    all_time: bool = False
    refunds_represented: bool = False
    points: list[AdminRevenueTrendPoint]


class AdminTopProductMetric(BaseModel):
    """Top product breakdown row derived from persisted order_items."""

    product_id: str
    product_name: str
    units_sold: int
    gross_revenue: Money
    collected_revenue: Money


class AdminCategoryBreakdownItem(BaseModel):
    """Category breakdown row derived from persisted order_items."""

    category_id: str
    category_name: str
    units_sold: int
    gross_revenue: Money
    collected_revenue: Money


class AdminOrderStatusBreakdownItem(BaseModel):
    """Order status distribution row."""

    status: str
    order_count: int
    gross_revenue: Money


class AdminAnalyticsBreakdownsResponse(BaseModel):
    """Combined product, category, and status breakdowns in Asia/Kolkata."""

    timezone: str = "Asia/Kolkata"
    start_date: date | None = None
    end_date: date | None = None
    all_time: bool = False
    top_products: list[AdminTopProductMetric]
    categories: list[AdminCategoryBreakdownItem]
    order_statuses: list[AdminOrderStatusBreakdownItem]


class AdminProductVariantSummary(BaseModel):
    """Admin variant DTO including inventory summary."""

    id: str
    sku: str
    label: str
    unit: str
    price: Money
    compare_at_price: Money | None = None
    is_active: bool
    on_hand: int
    reserved: int
    available: bool


class AdminProductDetail(BaseModel):
    """Admin product DTO including draft/active/archived status and inventory summary."""

    id: str
    slug: str
    name: str
    description: str
    status: str
    is_featured: bool
    category: CatalogueCategory
    images: list[CatalogueImage]
    media_video_url: str | None = None
    variants: list[AdminProductVariantSummary]
    total_on_hand: int
    total_reserved: int
    created_at: datetime
    updated_at: datetime


class ImageKitUploadAuthResponse(BaseModel):
    """Short-lived signed ImageKit client-side upload authorization payload."""

    token: str
    expire: int
    signature: str
    public_key: str
    url_endpoint: str
    folder: str
