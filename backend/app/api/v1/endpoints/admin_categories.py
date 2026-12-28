"""Admin category management endpoints."""

import re
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.errors import ConflictError, ValidationDomainError
from app.db.session import get_db
from app.models.category import Category
from app.models.user import User
from app.schemas.admin import AdminCategoryPayload
from app.schemas.catalogue import CatalogueCategory
from app.schemas.common import PaginatedList
from app.services.catalogue import _to_category_dto

router = APIRouter(prefix="/admin/categories", tags=["admin-categories"])


def _slugify_category(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "category"
    return base[:110]


@router.get("", response_model=PaginatedList[CatalogueCategory])
def list_admin_categories(
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> PaginatedList[CatalogueCategory]:
    """List all categories for admin management."""
    categories = db.scalars(
        select(Category).order_by(Category.sort_order.asc(), Category.name.asc(), Category.id.asc())
    ).all()
    return PaginatedList(
        items=[_to_category_dto(category) for category in categories],
        next_cursor=None,
    )


@router.post("", response_model=CatalogueCategory, status_code=status.HTTP_201_CREATED)
def create_admin_category(
    payload: AdminCategoryPayload,
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> CatalogueCategory:
    """Create a new product category."""
    clean_name = payload.name.strip()
    if not clean_name:
        raise ValidationDomainError(
            "Category name cannot be blank.",
            fields=[{"field": "name", "message": "Category name cannot be blank."}],
        )

    existing_by_name = db.scalar(
        select(Category).where(func.lower(Category.name) == clean_name.lower())
    )
    if existing_by_name is not None:
        raise ConflictError("A category with this name already exists.")

    base_slug = _slugify_category(clean_name)
    slug = base_slug
    if db.scalar(select(Category).where(Category.slug == slug)) is not None:
        slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"

    category = Category(
        name=clean_name,
        slug=slug,
        sort_order=payload.sort_order,
        is_active=payload.is_active,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return _to_category_dto(category)
