"""Admin product management endpoints (never mutating stock)."""

import re
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.dependencies import require_admin
from app.core.errors import NotFoundError, ValidationDomainError
from app.db.session import get_db
from app.models.category import Category
from app.models.inventory import InventoryBalance
from app.models.product import Product
from app.models.product_media import ProductMedia
from app.models.product_variant import ProductVariant
from app.models.user import User
from app.schemas.admin import AdminProductPayload, AdminProductUpdatePayload
from app.schemas.catalogue import CatalogueProduct
from app.services.catalogue import _to_product_dto

router = APIRouter(prefix="/admin/products", tags=["admin-products"])


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "product"
    return f"{base[:180]}-{uuid.uuid4().hex[:6]}"


@router.post("", response_model=CatalogueProduct, status_code=status.HTTP_201_CREATED)
async def create_admin_product(
    payload: AdminProductPayload,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CatalogueProduct:
    """Create a product with a primary variant without mutating stock."""
    try:
        parsed_category_id = uuid.UUID(payload.category_id)
    except ValueError as exc:
        raise ValidationDomainError(
            "Invalid category_id.",
            fields=[{"field": "category_id", "message": "Must be a valid UUID."}],
        ) from exc

    category = await db.get(Category, parsed_category_id)
    if category is None:
        raise NotFoundError(f"Category {payload.category_id} not found")

    clean_name = payload.name.strip()
    if not clean_name:
        raise ValidationDomainError(
            "Product name is required.",
            fields=[{"field": "name", "message": "Name cannot be blank."}],
        )

    product = Product(
        category_id=category.id,
        name=clean_name,
        slug=_slugify(clean_name),
        description=payload.description.strip(),
        status="active" if payload.is_active else "draft",
    )
    db.add(product)
    await db.flush()

    clean_unit = payload.unit.strip()
    variant = ProductVariant(
        product_id=product.id,
        sku=f"AFFO-{uuid.uuid4().hex[:8].upper()}",
        label=clean_unit,
        unit=clean_unit,
        price_minor=payload.price_minor,
        currency="INR",
        is_active=True,
        sort_order=0,
    )
    db.add(variant)
    await db.flush()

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

    await db.commit()

    stmt = (
        select(Product)
        .where(Product.id == product.id)
        .options(
            selectinload(Product.category),
            selectinload(Product.variants),
            selectinload(Product.media),
        )
    )
    loaded = (await db.execute(stmt)).scalar_one()
    return _to_product_dto(loaded, {variant.id: False})


@router.patch("/{product_id}", response_model=CatalogueProduct)
async def update_admin_product(
    product_id: str,
    payload: AdminProductUpdatePayload,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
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
    product = (await db.execute(stmt)).scalar_one_or_none()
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
        category = await db.get(Category, cat_id)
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
        if payload.unit is not None:
            clean_unit = payload.unit.strip()
            primary_variant.label = clean_unit
            primary_variant.unit = clean_unit
        if payload.price_minor is not None:
            primary_variant.price_minor = payload.price_minor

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

    await db.commit()

    refreshed = (await db.execute(stmt)).scalar_one()
    variant_ids = [v.id for v in refreshed.variants if v.is_active]
    availability: dict[uuid.UUID, bool] = {}
    if variant_ids:
        bal_stmt = select(InventoryBalance).where(InventoryBalance.variant_id.in_(variant_ids))
        for bal in (await db.execute(bal_stmt)).scalars().all():
            availability[bal.variant_id] = (bal.on_hand - bal.reserved) > 0
    return _to_product_dto(refreshed, availability)
