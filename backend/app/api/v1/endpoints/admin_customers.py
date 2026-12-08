"""Admin customer directory, detail, status, and deletion-request endpoints."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.errors import ValidationDomainError
from app.db.session import get_db
from app.models.user import User
from app.schemas.admin import (
    AdminCustomerDetail,
    AdminCustomerStatusPayload,
    AdminCustomerSummary,
    AdminDeletionRequestResolvePayload,
)
from app.schemas.common import PaginatedList
from app.services import customers as customers_service

router = APIRouter(prefix="/admin/customers", tags=["admin-customers"])


def _parse_uuid(raw_id: str, *, field: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw_id)
    except ValueError as exc:
        raise ValidationDomainError(
            f"Invalid {field}.",
            fields=[{"field": field, "message": "Must be a valid UUID."}],
        ) from exc


@router.get("", response_model=PaginatedList[AdminCustomerSummary])
def get_admin_customers(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    query: Annotated[str | None, Query(max_length=120)] = None,
    status: Annotated[
        Literal["active", "suspended", "pending_deletion", "deleted"] | None,
        Query(),
    ] = None,
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedList[AdminCustomerSummary]:
    """List registered customers with cursor pagination and safe field search."""
    return customers_service.list_customers(
        db,
        query=query,
        status=status,
        cursor=cursor,
        limit=limit,
    )


@router.get("/{customer_id}", response_model=AdminCustomerDetail)
def get_admin_customer_detail(
    customer_id: str,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminCustomerDetail:
    """Retrieve intentional safe customer details for admin support."""
    parsed_id = _parse_uuid(customer_id, field="customer_id")
    return customers_service.get_customer_detail(db, customer_id=parsed_id)


@router.patch("/{customer_id}/status", response_model=AdminCustomerDetail)
def update_admin_customer_status(
    customer_id: str,
    payload: AdminCustomerStatusPayload,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminCustomerDetail:
    """Update customer status (active <-> suspended) with audit trail."""
    parsed_id = _parse_uuid(customer_id, field="customer_id")
    result = customers_service.update_customer_status(
        db,
        customer_id=parsed_id,
        target_status=payload.status,
        reason=payload.reason,
        actor_user_id=admin_user.id,
        expected_updated_at=payload.expected_updated_at,
    )
    db.commit()
    return result


@router.post(
    "/{customer_id}/deletion-requests/{request_id}/resolve",
    response_model=AdminCustomerDetail,
)
def resolve_customer_deletion_request(
    customer_id: str,
    request_id: str,
    payload: AdminDeletionRequestResolvePayload,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminCustomerDetail:
    """Approve or reject a pending customer deletion request."""
    parsed_customer_id = _parse_uuid(customer_id, field="customer_id")
    parsed_request_id = _parse_uuid(request_id, field="request_id")
    result = customers_service.resolve_deletion_request(
        db,
        customer_id=parsed_customer_id,
        request_id=parsed_request_id,
        action=payload.action,
        actor_user_id=admin_user.id,
        reason=payload.reason,
    )
    db.commit()
    return result
