"""Public delivery slot lookup and admin delivery slot CRUD endpoints."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.errors import ValidationDomainError
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ApiErrorResponse, PaginatedList
from app.schemas.delivery import (
    AdminDeliveryDispatchMessageResponse,
    AdminDeliverySlotCreate,
    AdminDeliverySlotResponse,
    AdminDeliverySlotUpdate,
    AvailableDeliverySlotsResponse,
)
from app.services import delivery as delivery_service

router = APIRouter(tags=["delivery"])


def _parse_uuid(raw_id: str, *, field: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw_id)
    except ValueError as exc:
        raise ValidationDomainError(
            f"Invalid {field}.",
            fields=[{"field": field, "message": "Must be a valid UUID."}],
        ) from exc


@router.get(
    "/delivery/slots",
    response_model=AvailableDeliverySlotsResponse,
    responses={422: {"model": ApiErrorResponse}},
)
def get_available_delivery_slots(
    db: Annotated[Session, Depends(get_db)],
    slot_date: Annotated[date | None, Query()] = None,
) -> AvailableDeliverySlotsResponse:
    """List open delivery slots within Asia/Kolkata cutoff and remaining capacity."""
    return delivery_service.list_available_slots(db, slot_date=slot_date)


@router.get(
    "/admin/delivery/slots",
    response_model=PaginatedList[AdminDeliverySlotResponse],
    responses={401: {"model": ApiErrorResponse}, 403: {"model": ApiErrorResponse}},
)
def list_admin_delivery_slots(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    slot_date: Annotated[date | None, Query()] = None,
    is_active: Annotated[bool | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PaginatedList[AdminDeliverySlotResponse]:
    """List configured delivery slots for admin management."""
    return delivery_service.list_admin_slots(
        db,
        slot_date=slot_date,
        is_active=is_active,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/admin/delivery/slots",
    response_model=AdminDeliverySlotResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        422: {"model": ApiErrorResponse},
    },
)
def create_admin_delivery_slot(
    payload: AdminDeliverySlotCreate,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminDeliverySlotResponse:
    """Create a new configurable delivery slot with audit logging."""
    return delivery_service.create_admin_slot(
        db,
        actor_user_id=admin_user.id,
        payload=payload,
    )


@router.patch(
    "/admin/delivery/slots/{slot_id}",
    response_model=AdminDeliverySlotResponse,
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        409: {"model": ApiErrorResponse},
        422: {"model": ApiErrorResponse},
    },
)
def update_admin_delivery_slot(
    slot_id: str,
    payload: AdminDeliverySlotUpdate,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminDeliverySlotResponse:
    """Update an existing delivery slot with audit logging."""
    parsed_id = _parse_uuid(slot_id, field="slot_id")
    return delivery_service.update_admin_slot(
        db,
        actor_user_id=admin_user.id,
        slot_id=parsed_id,
        payload=payload,
    )


@router.delete(
    "/admin/delivery/slots/{slot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        409: {"model": ApiErrorResponse},
        422: {"model": ApiErrorResponse},
    },
)
def delete_admin_delivery_slot(
    slot_id: str,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Delete a delivery slot configuration with audit logging."""
    parsed_id = _parse_uuid(slot_id, field="slot_id")
    delivery_service.delete_admin_slot(
        db,
        actor_user_id=admin_user.id,
        slot_id=parsed_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/admin/delivery/orders/{order_id}/dispatch-message",
    response_model=AdminDeliveryDispatchMessageResponse,
    responses={
        401: {"model": ApiErrorResponse},
        403: {"model": ApiErrorResponse},
        404: {"model": ApiErrorResponse},
        409: {"model": ApiErrorResponse},
        422: {"model": ApiErrorResponse},
    },
)
def generate_admin_order_dispatch_message(
    order_id: str,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminDeliveryDispatchMessageResponse:
    """Generate a plain-text WhatsApp dispatch summary and share URL for an order."""
    parsed_id = _parse_uuid(order_id, field="order_id")
    return delivery_service.generate_order_dispatch_message(
        db,
        actor_user_id=admin_user.id,
        order_id=parsed_id,
    )
