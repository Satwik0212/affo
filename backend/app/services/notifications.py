"""Internal admin notification service."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, ValidationDomainError
from app.models.notification import Notification
from app.repositories import notifications as notifications_repo
from app.schemas.audit_notifications import (
    AdminNotificationBulkReadResponse,
    AdminNotificationItem,
    AdminNotificationListResponse,
)
from app.services import audit as audit_service


def _to_notification_item(notif: Notification) -> AdminNotificationItem:
    return AdminNotificationItem(
        id=str(notif.id),
        user_id=str(notif.user_id),
        channel=notif.channel,
        title=notif.title,
        body=notif.body,
        is_read=notif.is_read,
        read_at=notif.read_at,
        created_at=notif.created_at,
    )


def create_admin_notification(
    session: Session,
    *,
    target_user_id: uuid.UUID,
    channel: str,
    title: str,
    body: str,
    actor_user_id: uuid.UUID,
) -> AdminNotificationItem:
    """Create an internal notification for an active admin user."""
    clean_title = title.strip()
    clean_body = body.strip()
    if not clean_title:
        raise ValidationDomainError(
            "Notification title cannot be blank.",
            fields=[{"field": "title", "message": "Title cannot be blank."}],
        )
    if not clean_body:
        raise ValidationDomainError(
            "Notification body cannot be blank.",
            fields=[{"field": "body", "message": "Body cannot be blank."}],
        )

    target_admin = notifications_repo.get_active_admin_by_id(session, target_user_id)
    if target_admin is None:
        raise NotFoundError(f"Active admin user {target_user_id} was not found.")

    notif = notifications_repo.create_notification(
        session,
        user_id=target_admin.id,
        channel=channel,
        title=clean_title,
        body=clean_body,
    )
    audit_service.record_audit_event_safe(
        session,
        actor_user_id=actor_user_id,
        action="notification.created",
        entity_type="notification",
        entity_id=str(notif.id),
        payload={"channel": channel, "target_user_id": str(target_admin.id)},
    )
    return _to_notification_item(notif)


def list_admin_notifications(
    session: Session,
    *,
    user_id: uuid.UUID,
    is_read: bool | None = None,
    channel: str | None = None,
    cursor: str | None = None,
    limit: int = 20,
) -> AdminNotificationListResponse:
    """List notifications for the authenticated admin along with unread count."""
    rows, next_cursor = notifications_repo.list_user_notifications(
        session,
        user_id=user_id,
        is_read=is_read,
        channel=channel,
        cursor=cursor,
        limit=limit,
    )
    unread_count = notifications_repo.count_unread_notifications(session, user_id=user_id)
    return AdminNotificationListResponse(
        items=[_to_notification_item(row) for row in rows],
        unread_count=unread_count,
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )


def mark_notification_read(
    session: Session,
    *,
    notification_id: uuid.UUID,
    user_id: uuid.UUID,
) -> AdminNotificationItem:
    """Mark a single admin notification as read (idempotent)."""
    notif = notifications_repo.get_user_notification_for_update(
        session,
        notification_id=notification_id,
        user_id=user_id,
    )
    if notif is None:
        raise NotFoundError(f"Notification {notification_id} was not found.")

    if not notif.is_read:
        notif.is_read = True
        notif.read_at = datetime.now(UTC)
        session.flush()

    return _to_notification_item(notif)


def mark_all_notifications_read(
    session: Session,
    *,
    user_id: uuid.UUID,
) -> AdminNotificationBulkReadResponse:
    """Mark all unread notifications for the authenticated admin as read."""
    marked = notifications_repo.mark_all_read(
        session,
        user_id=user_id,
        now=datetime.now(UTC),
    )
    return AdminNotificationBulkReadResponse(
        marked_count=marked,
        unread_count=0,
    )
