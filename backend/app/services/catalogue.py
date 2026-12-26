"""Service layer for public catalogue reads and DTO mapping."""

import uuid

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, ValidationDomainError
from app.models.category import Category
from app.models.product import Product
from app.repositories import catalogue as catalogue_repo
from app.schemas.catalogue import (
    CatalogueCategory,
    CatalogueImage,
    CatalogueProduct,
    CatalogueProductVariant,
)
from app.schemas.common import Money, PaginatedList


def _to_category_dto(category: Category) -> CatalogueCategory:
    return CatalogueCategory(
        id=str(category.id),
        name=category.name,
        slug=category.slug,
        parent_id=str(category.parent_id) if category.parent_id is not None else None,
    )


def _to_product_dto(
    product: Product,
    availability: dict[uuid.UUID, bool],
) -> CatalogueProduct:
    images = [
        CatalogueImage(
            url=media.url,
            alt=media.alt_text or product.name,
        )
        for media in sorted(
            (m for m in product.media if m.media_type == "image"),
            key=lambda m: (not m.is_primary, m.sort_order, m.created_at, str(m.id)),
        )
    ]

    variants = [
        CatalogueProductVariant(
            id=str(variant.id),
            sku=variant.sku,
            label=variant.label,
            unit=variant.unit,
            price=Money(amount_minor=variant.price_minor, currency=variant.currency),
            compare_at_price=(
                Money(
                    amount_minor=getattr(variant, "compare_at_price_minor", None),
                    currency=variant.currency,
                )
                if getattr(variant, "compare_at_price_minor", None) is not None
                else None
            ),
            available=availability.get(variant.id, False),
        )
        for variant in sorted(
            (v for v in product.variants if v.is_active),
            key=lambda v: (v.sort_order, str(v.id)),
        )
    ]

    return CatalogueProduct(
        id=str(product.id),
        slug=product.slug,
        name=product.name,
        description=product.description,
        category=_to_category_dto(product.category),
        images=images,
        media_video_url=product.media_video_url,
        variants=variants,
    )


def list_categories(session: Session) -> PaginatedList[CatalogueCategory]:
    """Return active categories wrapped in PaginatedList."""
    categories = catalogue_repo.list_active_categories(session)
    return PaginatedList(
        items=[_to_category_dto(category) for category in categories],
        next_cursor=None,
        has_more=False,
    )


def list_products(
    session: Session,
    *,
    q: str | None = None,
    category_id: str | None = None,
    available_only: bool = False,
    sort: catalogue_repo.SortOption = "featured",
    cursor: str | None = None,
    limit: int = 20,
) -> PaginatedList[CatalogueProduct]:
    """List active products with filters and cursor pagination."""
    parsed_category_id: uuid.UUID | None = None
    if category_id:
        try:
            parsed_category_id = uuid.UUID(category_id)
        except ValueError as exc:
            raise ValidationDomainError(
                "Invalid category filter.",
                fields=[{"field": "category_id", "message": "Must be a valid UUID."}],
            ) from exc

    products, availability, next_cursor = catalogue_repo.list_products(
        session,
        q=q,
        category_id=parsed_category_id,
        available_only=available_only,
        sort=sort,
        cursor=cursor,
        limit=limit,
    )
    return PaginatedList(
        items=[_to_product_dto(product, availability) for product in products],
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )


def get_product_by_id(session: Session, product_id: str) -> CatalogueProduct:
    """Return a single active product or raise NotFoundError (404)."""
    try:
        parsed_id = uuid.UUID(product_id)
    except ValueError as exc:
        raise NotFoundError(f"Product {product_id} not found") from exc

    record = catalogue_repo.get_active_product_by_id(session, parsed_id)
    if record is None:
        raise NotFoundError(f"Product {product_id} not found")

    product, availability = record
    return _to_product_dto(product, availability)
