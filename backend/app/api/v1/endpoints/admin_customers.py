"""Admin customer directory endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.models.user import User
from app.repositories import customers as customers_repo
from app.schemas.admin import AdminCustomerSummary
from app.schemas.common import PaginatedList

router = APIRouter(prefix="/admin/customers", tags=["admin-customers"])


@router.get("", response_model=PaginatedList[AdminCustomerSummary])
def get_admin_customers(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    cursor: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
) -> PaginatedList[AdminCustomerSummary]:
    """List registered customers for admin directory."""
    rows, next_cursor = customers_repo.list_customers(db, cursor=cursor, limit=limit)
    return PaginatedList(
        items=[
            AdminCustomerSummary(
                id=str(user.id),
                name=user.name,
                phone=user.phone,
                email=user.email,
                status=user.status,
                created_at=user.created_at,
            )
            for user in rows
        ],
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )
