"""Database repository for public catalogue categories and products."""

import base64
import uuid
from typing import Literal

from sqlalchemy import asc, desc, exists, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ValidationDomainError
from app.models.category import Category
from app.models.inventory import InventoryBalance
from app.models.product import Product
from app.models.product_variant import ProductVariant

SortOption = Literal["featured", "price_asc", "price_desc"]


def encode_offset_cursor(offset: int) -> str:
    """Encode a non-negative pagination offset into an opaque cursor string."""
    raw = f"offset:{offset}".encode("ascii")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def decode_offset_cursor(cursor: str | None) -> int:
    """Decode an opaque pagination cursor into a non-negative integer offset."""
    if not cursor:
        return 0
    try:
        decoded = base64.urlsafe_b64decode(cursor.encode("ascii")).decode("ascii")
        prefix, value = decoded.split(":", 1)
        if prefix != "offset":
            raise ValueError("Invalid cursor prefix")
        offset = int(value)
        if offset < 0:
            raise ValueError("Negative offset")
        return offset
    except Exception as exc:
        raise ValidationDomainError(
            "Invalid pagination cursor.",
            fields=[{"field": "cursor", "message": "Malformed cursor."}],
        ) from exc


def list_active_categories(session: Session) -> list[Category]:
    """Return all active categories in deterministic sort order."""
    stmt = (
        select(Category)
        .where(Category.is_active.is_(True))
        .order_by(Category.sort_order.asc(), Category.id.asc())
    )
    return list(session.scalars(stmt).all())


def _fetch_variant_availability(
    session: Session,
    variant_ids: list[uuid.UUID],
) -> dict[uuid.UUID, bool]:
    """Map each variant ID to whether (on_hand - reserved) > 0."""
    if not variant_ids:
        return {}
    stmt = select(
        InventoryBalance.variant_id,
        InventoryBalance.on_hand,
        InventoryBalance.reserved,
    ).where(InventoryBalance.variant_id.in_(variant_ids))
    result = session.execute(stmt)
    return {
        row.variant_id: (row.on_hand - row.reserved) > 0
        for row in result.all()
    }


def list_products(
    session: Session,
    *,
    q: str | None = None,
    category_id: uuid.UUID | None = None,
    available_only: bool = False,
    sort: SortOption = "featured",
    cursor: str | None = None,
    limit: int = 20,
) -> tuple[list[Product], dict[uuid.UUID, bool], str | None]:
    """Query active products with filters, deterministic sorting, and cursor pagination."""
    offset = decode_offset_cursor(cursor)

    stmt = (
        select(Product)
        .join(Category, Product.category_id == Category.id)
        .where(
            Product.status == "active",
            Category.is_active.is_(True),
            Product.variants.any(ProductVariant.is_active.is_(True)),
        )
        .options(
            selectinload(Product.category),
            selectinload(Product.variants),
            selectinload(Product.media),
        )
    )

    if q and q.strip():
        escaped_q = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_q}%"
        stmt = stmt.where(
            or_(
                Product.name.ilike(pattern, escape="\\"),
                Product.description.ilike(pattern, escape="\\"),
            )
        )

    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)

    if available_only:
        available_variant_exists = exists(
            select(ProductVariant.id)
            .join(InventoryBalance, InventoryBalance.variant_id == ProductVariant.id)
            .where(
                ProductVariant.product_id == Product.id,
                ProductVariant.is_active.is_(True),
                (InventoryBalance.on_hand - InventoryBalance.reserved) > 0,
            )
        )
        stmt = stmt.where(available_variant_exists)

    min_price_subq = (
        select(func.min(ProductVariant.price_minor))
        .where(
            ProductVariant.product_id == Product.id,
            ProductVariant.is_active.is_(True),
        )
        .correlate(Product)
        .scalar_subquery()
    )

    if sort == "price_asc":
        stmt = stmt.order_by(asc(min_price_subq).nulls_last(), Product.id.asc())
    elif sort == "price_desc":
        stmt = stmt.order_by(desc(min_price_subq).nulls_last(), Product.id.asc())
    else:
        stmt = stmt.order_by(
            Product.is_featured.desc(),
            Product.created_at.desc(),
            Product.id.asc(),
        )

    stmt = stmt.offset(offset).limit(limit + 1)
    rows = list(session.scalars(stmt).unique().all())

    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        next_cursor = encode_offset_cursor(offset + limit)

    variant_ids = [
        variant.id
        for product in rows
        for variant in product.variants
        if variant.is_active
    ]
    availability = _fetch_variant_availability(session, variant_ids)
    return rows, availability, next_cursor


def get_active_product_by_id(
    session: Session,
    product_id: uuid.UUID,
) -> tuple[Product, dict[uuid.UUID, bool]] | None:
    """Fetch a single active product by ID along with its variant availability map."""
    stmt = (
        select(Product)
        .join(Category, Product.category_id == Category.id)
        .where(
            Product.id == product_id,
            Product.status == "active",
            Category.is_active.is_(True),
            Product.variants.any(ProductVariant.is_active.is_(True)),
        )
        .options(
            selectinload(Product.category),
            selectinload(Product.variants),
            selectinload(Product.media),
        )
    )
    product = session.scalar(stmt)
    if product is None:
        return None

    variant_ids = [variant.id for variant in product.variants if variant.is_active]
    availability = _fetch_variant_availability(session, variant_ids)
    return product, availability
