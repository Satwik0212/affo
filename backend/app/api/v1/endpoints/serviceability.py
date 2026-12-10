"""Public PIN serviceability check and admin PIN configuration endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.errors import ValidationDomainError
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ApiErrorResponse, PaginatedList
from app.schemas.serviceability import (
    AdminServiceablePincodeCreate,
    AdminServiceablePincodeResponse,
    AdminServiceablePincodeUpdate,
    ServiceabilityCheckRequest,
    ServiceabilityCheckResponse,
)
from app.services import serviceability as serviceability_service

router = APIRouter(tags=["serviceability"])


def _parse_uuid(raw_id: str, *, field: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw_id)
    except ValueError as exc:
        raise ValidationDomainError(
            f"Invalid {field}.",
            fields=[{"field": field, "message": "Must be a valid UUID."}],
        ) from exc


@router.post(
    "/serviceability/check",
    response_model=ServiceabilityCheckResponse,
    responses={422: {"model": ApiErrorResponse}},
)
def post_check_serviceability(
    payload: ServiceabilityCheckRequest,
    db: Annotated[Session, Depends(get_db)],
) -> ServiceabilityCheckResponse:
    """Check whether a 6-digit PIN code is currently serviceable (fail-closed)."""
    return serviceability_service.check_pincode_serviceability(
        db,
        pincode=payload.pincode,
    )


@router.get(
    "/serviceability/check",
    response_model=ServiceabilityCheckResponse,
    responses={422: {"model": ApiErrorResponse}},
)
def get_check_serviceability(
    pincode: Annotated[str, Query(min_length=6, max_length=16)],
    db: Annotated[Session, Depends(get_db)],
) -> ServiceabilityCheckResponse:
    """Check whether a 6-digit PIN code is currently serviceable via query param."""
    return serviceability_service.check_pincode_serviceability(
        db,
        pincode=pincode,
    )


@router.get(
    "/admin/serviceability/pincodes",
    response_model=PaginatedList[AdminServiceablePincodeResponse],
    responses={401: {"model": ApiErrorResponse}, 403: {"model": ApiErrorResponse}},
)
def list_admin_serviceable_pincodes(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    is_active: Annotated[bool | None, Query()] = None,
    query: Annotated[str | None, Query(max_length=120)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PaginatedList[AdminServiceablePincodeResponse]:
    """List configured serviceable PIN codes for admin management."""
    return serviceability_service.list_admin_pincodes(
        db,
        is_active=is_active,
        query=query,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/admin/serviceability/pincodes",
    response_model=AdminServiceablePincodeResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        409: {"model": ApiErrorResponse},
        422: {"model": ApiErrorResponse},
    },
)
def create_admin_serviceable_pincode(
    payload: AdminServiceablePincodeCreate,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminServiceablePincodeResponse:
    """Create a new serviceable PIN code configuration with audit logging."""
    return serviceability_service.create_admin_pincode(
        db,
        actor_user_id=admin_user.id,
        payload=payload,
    )


@router.patch(
    "/admin/serviceability/pincodes/{pincode_id}",
    response_model=AdminServiceablePincodeResponse,
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        422: {"model": ApiErrorResponse},
    },
)
def update_admin_serviceable_pincode(
    pincode_id: str,
    payload: AdminServiceablePincodeUpdate,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminServiceablePincodeResponse:
    """Update or toggle an existing serviceable PIN code with audit logging."""
    parsed_id = _parse_uuid(pincode_id, field="pincode_id")
    return serviceability_service.update_admin_pincode(
        db,
        actor_user_id=admin_user.id,
        pincode_id=parsed_id,
        payload=payload,
    )


@router.delete(
    "/admin/serviceability/pincodes/{pincode_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        422: {"model": ApiErrorResponse},
    },
)
def delete_admin_serviceable_pincode(
    pincode_id: str,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Delete a serviceable PIN code configuration with audit logging."""
    parsed_id = _parse_uuid(pincode_id, field="pincode_id")
    serviceability_service.delete_admin_pincode(
        db,
        actor_user_id=admin_user.id,
        pincode_id=parsed_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
