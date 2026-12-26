"""Public catalogue Pydantic schemas matching frontend/src/lib/api/types.ts."""

from pydantic import BaseModel

from app.schemas.common import Money


class CatalogueCategory(BaseModel):
    """Public product category DTO."""

    id: str
    name: str
    slug: str
    parent_id: str | None = None


class CatalogueImage(BaseModel):
    """Product gallery image DTO."""

    url: str
    alt: str


class CatalogueProductVariant(BaseModel):
    """Sellable product variant DTO."""

    id: str
    sku: str | None = None
    label: str
    unit: str
    price: Money
    compare_at_price: Money | None = None
    available: bool


class CatalogueProduct(BaseModel):
    """Public product detail/list item DTO."""

    id: str
    slug: str
    name: str
    description: str
    category: CatalogueCategory
    images: list[CatalogueImage]
    media_video_url: str | None = None
    variants: list[CatalogueProductVariant]
