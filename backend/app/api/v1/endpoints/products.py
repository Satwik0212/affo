"""Public product catalogue endpoints."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.catalogue import CatalogueProduct
from app.schemas.common import PaginatedList
from app.services import catalogue as catalogue_service

router = APIRouter(prefix="/products", tags=["catalogue"])


@router.get("", response_model=PaginatedList[CatalogueProduct])
async def get_products(
    db: Annotated[AsyncSession, Depends(get_db)],
    q: str | None = Query(default=None),
    category_id: str | None = Query(default=None),
    available_only: bool = Query(default=False),
    sort: Literal["featured", "price_asc", "price_desc"] = Query(default="featured"),
    cursor: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
) -> PaginatedList[CatalogueProduct]:
    """List active products with optional search, filtering, sorting, and pagination."""
    return await catalogue_service.list_products(
        db,
        q=q,
        category_id=category_id,
        available_only=available_only,
        sort=sort,
        cursor=cursor,
        limit=limit,
    )


@router.get("/{product_id}", response_model=CatalogueProduct)
async def get_product_by_id(
    product_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CatalogueProduct:
    """Fetch a single active product by ID."""
    return await catalogue_service.get_product_by_id(db, product_id)
