"""Internal admin and customer notification services."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, ValidationDomainError
from app.models.notification import Notification
from app.repositories import notifications as notifications_repo
from app.schemas.audit_notifications import (
    AdminNotificationBulkReadResponse,
    AdminNotificationItem,
    AdminNotificationListResponse,
    CustomerNotificationBulkReadResponse,
    CustomerNotificationItem,
    CustomerNotificationListResponse,
)
from app.services import audit as audit_service

DEFAULT_NOTIFICATION_RETENTION_DAYS = 90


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


def get_notification_retention_cutoff(
    retention_days: int = DEFAULT_NOTIFICATION_RETENTION_DAYS,
    *,
    now: datetime | None = None,
) -> datetime:
    """Compute the UTC cutoff timestamp for the notification retention window."""
    if retention_days <= 0:
        raise ValidationDomainError(
            "Retention days must be a positive integer.",
            fields=[{"field": "retention_days", "message": "Must be greater than zero."}],
        )
    reference = now if now is not None else datetime.now(UTC)
    return reference - timedelta(days=retention_days)


def _to_customer_notification_item(notif: Notification) -> CustomerNotificationItem:
    return CustomerNotificationItem(
        id=str(notif.id),
        channel=notif.channel,
        title=notif.title,
        body=notif.body,
        is_read=notif.is_read,
        read_at=notif.read_at,
        created_at=notif.created_at,
    )


def list_customer_notifications(
    session: Session,
    *,
    user_id: uuid.UUID,
    is_read: bool | None = None,
    cursor: str | None = None,
    limit: int = 20,
    retention_days: int = DEFAULT_NOTIFICATION_RETENTION_DAYS,
) -> CustomerNotificationListResponse:
    """List customer notifications within the retention window with keyset pagination."""
    cutoff = get_notification_retention_cutoff(retention_days)
    stmt = select(Notification).where(
        Notification.user_id == user_id,
        Notification.created_at >= cutoff,
    )
    if is_read is not None:
        stmt = stmt.where(Notification.is_read.is_(is_read))

    if cursor is not None:
        c_created_at, c_id = notifications_repo._decode_cursor(cursor)
        stmt = stmt.where(
            or_(
                Notification.created_at < c_created_at,
                and_(Notification.created_at == c_created_at, Notification.id < c_id),
            )
        )

    stmt = stmt.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit + 1)
    rows = list(session.scalars(stmt).all())
    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        last = rows[-1]
        next_cursor = notifications_repo._encode_cursor(last.created_at, last.id)

    unread_count = session.execute(
        select(func.count(Notification.id)).where(
            Notification.user_id == user_id,
            Notification.is_read.is_(False),
            Notification.created_at >= cutoff,
        )
    ).scalar_one()

    return CustomerNotificationListResponse(
        items=[_to_customer_notification_item(row) for row in rows],
        unread_count=int(unread_count or 0),
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )


def mark_customer_notification_read(
    session: Session,
    *,
    notification_id: uuid.UUID,
    user_id: uuid.UUID,
) -> CustomerNotificationItem:
    """Mark a single customer-owned notification as read (idempotent)."""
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

    return _to_customer_notification_item(notif)


def mark_all_customer_notifications_read(
    session: Session,
    *,
    user_id: uuid.UUID,
    retention_days: int = DEFAULT_NOTIFICATION_RETENTION_DAYS,
) -> CustomerNotificationBulkReadResponse:
    """Mark all unread customer notifications within the retention window as read."""
    now = datetime.now(UTC)
    cutoff = get_notification_retention_cutoff(retention_days, now=now)
    unread = list(
        session.scalars(
            select(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
                Notification.created_at >= cutoff,
            )
            .with_for_update()
        ).all()
    )
    for notif in unread:
        notif.is_read = True
        notif.read_at = now
    session.flush()
    return CustomerNotificationBulkReadResponse(
        marked_count=len(unread),
        unread_count=0,
    )


def purge_expired_notifications(
    session: Session,
    *,
    retention_days: int = DEFAULT_NOTIFICATION_RETENTION_DAYS,
    now: datetime | None = None,
) -> int:
    """Delete notifications older than the configured retention window."""
    cutoff = get_notification_retention_cutoff(retention_days, now=now)
    result = session.execute(delete(Notification).where(Notification.created_at < cutoff))
    session.flush()
    return int(result.rowcount or 0)
