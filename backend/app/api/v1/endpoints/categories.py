"""Public category endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.catalogue import CatalogueCategory
from app.schemas.common import PaginatedList
from app.services import catalogue as catalogue_service

router = APIRouter(prefix="/categories", tags=["catalogue"])


@router.get("", response_model=PaginatedList[CatalogueCategory])
async def get_categories(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PaginatedList[CatalogueCategory]:
    """List active product categories."""
    return await catalogue_service.list_categories(db)
