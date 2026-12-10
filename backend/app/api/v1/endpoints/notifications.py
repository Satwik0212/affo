"""Customer website notification endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.errors import ValidationDomainError
from app.db.session import get_db
from app.models.user import User
from app.schemas.audit_notifications import (
    CustomerNotificationBulkReadResponse,
    CustomerNotificationItem,
    CustomerNotificationListResponse,
)
from app.services import notifications as notifications_service

router = APIRouter(prefix="/me/notifications", tags=["notifications"])


def _parse_uuid(raw_id: str, *, field: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw_id)
    except ValueError as exc:
        raise ValidationDomainError(
            f"Invalid {field}.",
            fields=[{"field": field, "message": "Must be a valid UUID."}],
        ) from exc


@router.get("", response_model=CustomerNotificationListResponse)
def list_my_notifications(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    is_read: Annotated[bool | None, Query()] = None,
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> CustomerNotificationListResponse:
    """List website notifications for the authenticated customer."""
    return notifications_service.list_customer_notifications(
        db,
        user_id=current_user.id,
        is_read=is_read,
        cursor=cursor,
        limit=limit,
    )


@router.post("/{notification_id}/read", response_model=CustomerNotificationItem)
def mark_my_notification_read(
    notification_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CustomerNotificationItem:
    """Mark a single customer notification as read (idempotent)."""
    parsed_id = _parse_uuid(notification_id, field="notification_id")
    item = notifications_service.mark_customer_notification_read(
        db,
        notification_id=parsed_id,
        user_id=current_user.id,
    )
    db.commit()
    return item


@router.post("/read-all", response_model=CustomerNotificationBulkReadResponse)
def mark_all_my_notifications_read(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CustomerNotificationBulkReadResponse:
    """Mark all unread website notifications for the authenticated customer as read."""
    result = notifications_service.mark_all_customer_notifications_read(
        db,
        user_id=current_user.id,
    )
    db.commit()
    return result
