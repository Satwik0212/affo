"""Internal admin notification endpoints."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.errors import ValidationDomainError
from app.db.session import get_db
from app.models.user import User
from app.schemas.audit_notifications import (
    AdminNotificationBulkReadResponse,
    AdminNotificationCreatePayload,
    AdminNotificationItem,
    AdminNotificationListResponse,
)
from app.services import notifications as notifications_service

router = APIRouter(prefix="/admin/notifications", tags=["admin-notifications"])


def _parse_uuid(raw_id: str, *, field: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw_id)
    except ValueError as exc:
        raise ValidationDomainError(
            f"Invalid {field}.",
            fields=[{"field": field, "message": "Must be a valid UUID."}],
        ) from exc


@router.get("", response_model=AdminNotificationListResponse)
def get_admin_notifications(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    is_read: Annotated[bool | None, Query()] = None,
    channel: Annotated[Literal["in_app", "email", "sms", "whatsapp"] | None, Query()] = None,
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AdminNotificationListResponse:
    """List internal notifications for the authenticated admin user."""
    return notifications_service.list_admin_notifications(
        db,
        user_id=admin_user.id,
        is_read=is_read,
        channel=channel,
        cursor=cursor,
        limit=limit,
    )


@router.post(
    "",
    response_model=AdminNotificationItem,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_notification(
    payload: AdminNotificationCreatePayload,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminNotificationItem:
    """Create an internal notification for an active admin user."""
    target_id = (
        _parse_uuid(payload.target_user_id, field="target_user_id")
        if payload.target_user_id is not None
        else admin_user.id
    )
    item = notifications_service.create_admin_notification(
        db,
        target_user_id=target_id,
        channel=payload.channel,
        title=payload.title,
        body=payload.body,
        actor_user_id=admin_user.id,
    )
    db.commit()
    return item


@router.post("/{notification_id}/read", response_model=AdminNotificationItem)
def mark_admin_notification_read(
    notification_id: str,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminNotificationItem:
    """Mark a single admin notification as read (idempotent)."""
    parsed_id = _parse_uuid(notification_id, field="notification_id")
    item = notifications_service.mark_notification_read(
        db,
        notification_id=parsed_id,
        user_id=admin_user.id,
    )
    db.commit()
    return item


@router.post("/read-all", response_model=AdminNotificationBulkReadResponse)
def mark_all_admin_notifications_read(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminNotificationBulkReadResponse:
    """Mark all unread notifications for the authenticated admin as read."""
    result = notifications_service.mark_all_notifications_read(db, user_id=admin_user.id)
    db.commit()
    return result
