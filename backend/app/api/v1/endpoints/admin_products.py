"""Admin product management endpoints (never mutating stock)."""

import re
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies import require_admin
from app.core.errors import NotFoundError, ValidationDomainError
from app.db.session import get_db
from app.models.category import Category
from app.models.inventory import InventoryBalance
from app.models.product import Product
from app.models.product_media import ProductMedia
from app.models.product_variant import ProductVariant
from app.models.user import User
from app.repositories.catalogue import decode_offset_cursor, encode_offset_cursor
from app.schemas.admin import (
    AdminProductDetail,
    AdminProductPayload,
    AdminProductUpdatePayload,
    AdminProductVariantSummary,
)
from app.schemas.catalogue import CatalogueCategory, CatalogueImage, CatalogueProduct
from app.schemas.common import Money, PaginatedList
from app.services.catalogue import _to_product_dto

router = APIRouter(prefix="/admin/products", tags=["admin-products"])


def _validate_compare_at_price(price_minor: int, compare_at_price_minor: int | None) -> None:
    if compare_at_price_minor is not None and compare_at_price_minor <= price_minor:
        raise ValidationDomainError(
            "Compare-at price must be greater than selling price.",
            fields=[
                {
                    "field": "compare_at_price_minor",
                    "message": "Compare-at price must be greater than price_minor.",
                }
            ],
        )


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "product"
    return f"{base[:180]}-{uuid.uuid4().hex[:6]}"


def _to_admin_product_detail(
    product: Product,
    balances_by_variant_id: dict[uuid.UUID, InventoryBalance],
) -> AdminProductDetail:
    variant_dtos: list[AdminProductVariantSummary] = []
    total_on_hand = 0
    total_reserved = 0
    for variant in sorted(product.variants, key=lambda v: (v.sort_order, v.id)):
        bal = balances_by_variant_id.get(variant.id)
        on_hand = bal.on_hand if bal is not None else 0
        reserved = bal.reserved if bal is not None else 0
        total_on_hand += on_hand
        total_reserved += reserved
        compare_at_minor = getattr(variant, "compare_at_price_minor", None)
        variant_dtos.append(
            AdminProductVariantSummary(
                id=str(variant.id),
                sku=variant.sku,
                label=variant.label,
                unit=variant.unit,
                price=Money(amount_minor=variant.price_minor, currency=variant.currency),
                compare_at_price=(
                    Money(amount_minor=compare_at_minor, currency=variant.currency)
                    if compare_at_minor is not None
                    else None
                ),
                is_active=variant.is_active,
                on_hand=on_hand,
                reserved=reserved,
                available=variant.is_active and (on_hand - reserved) > 0,
            )
        )

    images = [
        CatalogueImage(url=m.url, alt=m.alt_text)
        for m in sorted(product.media, key=lambda m: (not m.is_primary, m.sort_order, m.id))
        if m.media_type == "image"
    ]
    return AdminProductDetail(
        id=str(product.id),
        slug=product.slug,
        name=product.name,
        description=product.description,
        status=product.status,
        is_featured=product.is_featured,
        category=CatalogueCategory(
            id=str(product.category.id),
            name=product.category.name,
            slug=product.category.slug,
            parent_id=str(product.category.parent_id) if product.category.parent_id else None,
        ),
        images=images,
        media_video_url=product.media_video_url,
        variants=variant_dtos,
        total_on_hand=total_on_hand,
        total_reserved=total_reserved,
        created_at=product.created_at,
        updated_at=product.updated_at,
    )


@router.get("", response_model=PaginatedList[AdminProductDetail])
def list_admin_products(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    cursor: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    product_status: str | None = Query(default=None, alias="status"),
) -> PaginatedList[AdminProductDetail]:
    """List all products (draft, active, archived) with variants and inventory summary."""
    offset = decode_offset_cursor(cursor)
    stmt = (
        select(Product)
        .options(
            selectinload(Product.category),
            selectinload(Product.media),
            selectinload(Product.variants),
        )
        .order_by(Product.created_at.desc(), Product.id.desc())
    )
    if product_status and product_status != "all":
        stmt = stmt.where(Product.status == product_status)
    rows = list(db.scalars(stmt.offset(offset).limit(limit + 1)).all())
    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        next_cursor = encode_offset_cursor(offset + limit)

    variant_ids = [v.id for p in rows for v in p.variants]
    balances: dict[uuid.UUID, InventoryBalance] = {}
    if variant_ids:
        balances = {
            b.variant_id: b
            for b in db.scalars(
                select(InventoryBalance).where(InventoryBalance.variant_id.in_(variant_ids))
            )
        }
    return PaginatedList(
        items=[_to_admin_product_detail(p, balances) for p in rows],
        next_cursor=next_cursor,
    )


@router.get("/{product_id}", response_model=AdminProductDetail)
def get_admin_product(
    product_id: str,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminProductDetail:
    """Fetch a single product (any status) with variants and inventory summary."""
    try:
        parsed_id = uuid.UUID(product_id)
    except ValueError as exc:
        raise NotFoundError(f"Product {product_id} not found") from exc

    stmt = (
        select(Product)
        .where(Product.id == parsed_id)
        .options(
            selectinload(Product.category),
            selectinload(Product.media),
            selectinload(Product.variants),
        )
    )
    product = db.scalar(stmt)
    if product is None:
        raise NotFoundError(f"Product {product_id} not found")

    variant_ids = [v.id for v in product.variants]
    balances: dict[uuid.UUID, InventoryBalance] = {}
    if variant_ids:
        balances = {
            b.variant_id: b
            for b in db.scalars(
                select(InventoryBalance).where(InventoryBalance.variant_id.in_(variant_ids))
            )
        }
    return _to_admin_product_detail(product, balances)


@router.post("", response_model=CatalogueProduct, status_code=status.HTTP_201_CREATED)
def create_admin_product(
    payload: AdminProductPayload,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> CatalogueProduct:
    """Create a product with a primary variant without mutating stock."""
    try:
        parsed_category_id = uuid.UUID(payload.category_id)
    except ValueError as exc:
        raise ValidationDomainError(
            "Invalid category_id.",
            fields=[{"field": "category_id", "message": "Must be a valid UUID."}],
        ) from exc

    category = db.get(Category, parsed_category_id)
    if category is None:
        raise NotFoundError(f"Category {payload.category_id} not found")

    clean_name = payload.name.strip()
    if not clean_name:
        raise ValidationDomainError(
            "Product name is required.",
            fields=[{"field": "name", "message": "Name cannot be blank."}],
        )

    _validate_compare_at_price(payload.price_minor, payload.compare_at_price_minor)

    product = Product(
        category_id=category.id,
        name=clean_name,
        slug=_slugify(clean_name),
        description=payload.description.strip(),
        status="active" if payload.is_active else "draft",
    )
    db.add(product)
    db.flush()

    clean_unit = payload.unit.strip()
    variant = ProductVariant(
        product_id=product.id,
        sku=f"AFFO-{uuid.uuid4().hex[:8].upper()}",
        label=clean_unit,
        unit=clean_unit,
        price_minor=payload.price_minor,
        compare_at_price_minor=payload.compare_at_price_minor,
        currency="INR",
        is_active=True,
        sort_order=0,
    )
    db.add(variant)
    db.flush()

    db.add(InventoryBalance(variant_id=variant.id, on_hand=0, reserved=0))

    if payload.image_url and payload.image_url.strip():
        db.add(
            ProductMedia(
                product_id=product.id,
                url=payload.image_url.strip(),
                alt_text=clean_name,
                media_type="image",
                is_primary=True,
                sort_order=0,
            )
        )

    db.commit()

    stmt = (
        select(Product)
        .where(Product.id == product.id)
        .options(
            selectinload(Product.category),
            selectinload(Product.variants),
            selectinload(Product.media),
        )
    )
    loaded = db.scalar(stmt)
    assert loaded is not None
    return _to_product_dto(loaded, {variant.id: False})


@router.patch("/{product_id}", response_model=CatalogueProduct)
def update_admin_product(
    product_id: str,
    payload: AdminProductUpdatePayload,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> CatalogueProduct:
    """Update product metadata and primary variant pricing without mutating stock."""
    try:
        parsed_id = uuid.UUID(product_id)
    except ValueError as exc:
        raise NotFoundError(f"Product {product_id} not found") from exc

    stmt = (
        select(Product)
        .where(Product.id == parsed_id)
        .options(
            selectinload(Product.category),
            selectinload(Product.variants),
            selectinload(Product.media),
        )
    )
    product = db.scalar(stmt)
    if product is None:
        raise NotFoundError(f"Product {product_id} not found")

    if payload.category_id is not None:
        try:
            cat_id = uuid.UUID(payload.category_id)
        except ValueError as exc:
            raise ValidationDomainError(
                "Invalid category_id.",
                fields=[{"field": "category_id", "message": "Must be a valid UUID."}],
            ) from exc
        category = db.get(Category, cat_id)
        if category is None:
            raise NotFoundError(f"Category {payload.category_id} not found")
        product.category_id = category.id

    if payload.name is not None:
        product.name = payload.name.strip()
    if payload.description is not None:
        product.description = payload.description.strip()
    if payload.is_active is not None:
        product.status = "active" if payload.is_active else "draft"

    if product.variants:
        primary_variant = sorted(product.variants, key=lambda v: (v.sort_order, str(v.id)))[0]
        next_price_minor = (
            payload.price_minor if payload.price_minor is not None else primary_variant.price_minor
        )
        has_compare_at = "compare_at_price_minor" in payload.model_fields_set
        next_compare_at = (
            payload.compare_at_price_minor
            if has_compare_at
            else primary_variant.compare_at_price_minor
        )
        _validate_compare_at_price(next_price_minor, next_compare_at)
        if payload.unit is not None:
            clean_unit = payload.unit.strip()
            primary_variant.label = clean_unit
            primary_variant.unit = clean_unit
        if payload.price_minor is not None:
            primary_variant.price_minor = payload.price_minor
        if has_compare_at:
            primary_variant.compare_at_price_minor = payload.compare_at_price_minor

    if payload.image_url is not None and payload.image_url.strip():
        clean_url = payload.image_url.strip()
        if product.media:
            primary_media = sorted(product.media, key=lambda m: (not m.is_primary, m.sort_order))[0]
            primary_media.url = clean_url
        else:
            db.add(
                ProductMedia(
                    product_id=product.id,
                    url=clean_url,
                    alt_text=product.name,
                    media_type="image",
                    is_primary=True,
                    sort_order=0,
                )
            )

    db.commit()

    refreshed = db.scalar(stmt.execution_options(populate_existing=True))
    assert refreshed is not None
    variant_ids = [v.id for v in refreshed.variants if v.is_active]
    availability: dict[uuid.UUID, bool] = {}
    if variant_ids:
        bal_stmt = select(InventoryBalance).where(InventoryBalance.variant_id.in_(variant_ids))
        for bal in db.scalars(bal_stmt).all():
            availability[bal.variant_id] = (bal.on_hand - bal.reserved) > 0
    return _to_product_dto(refreshed, availability)
