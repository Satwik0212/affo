"""PostgreSQL repository for internal admin notifications."""

from __future__ import annotations

import base64
import json
import uuid
from datetime import datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ValidationDomainError
from app.models.notification import Notification
from app.models.user import User


def _encode_cursor(created_at: datetime, notification_id: uuid.UUID) -> str:
    raw = json.dumps(
        {"created_at": created_at.isoformat(), "id": str(notification_id)},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict) or "created_at" not in data or "id" not in data:
            raise ValueError("Invalid cursor keys.")
        return datetime.fromisoformat(str(data["created_at"])), uuid.UUID(str(data["id"]))
    except Exception as exc:
        raise ValidationDomainError(
            "Invalid pagination cursor.",
            fields=[{"field": "cursor", "message": "Malformed cursor."}],
        ) from exc


def get_active_admin_by_id(session: Session, user_id: uuid.UUID) -> User | None:
    """Fetch an active admin User record."""
    return session.scalar(
        select(User).where(
            User.id == user_id,
            User.role == "admin",
            User.status == "active",
        )
    )


def create_notification(
    session: Session,
    *,
    user_id: uuid.UUID,
    channel: str,
    title: str,
    body: str,
) -> Notification:
    """Insert a new Notification row."""
    notif = Notification(
        user_id=user_id,
        channel=channel,
        title=title,
        body=body,
        is_read=False,
    )
    session.add(notif)
    session.flush()
    return notif


def count_unread_notifications(session: Session, *, user_id: uuid.UUID) -> int:
    """Count unread notifications for a user."""
    count = session.execute(
        select(func.count(Notification.id)).where(
            Notification.user_id == user_id,
            Notification.is_read.is_(False),
        )
    ).scalar_one()
    return int(count or 0)


def list_user_notifications(
    session: Session,
    *,
    user_id: uuid.UUID,
    is_read: bool | None = None,
    channel: str | None = None,
    cursor: str | None = None,
    limit: int = 20,
) -> tuple[list[Notification], str | None]:
    """List notifications strictly scoped to user_id with keyset cursor pagination."""
    stmt = select(Notification).where(Notification.user_id == user_id)

    if is_read is not None:
        stmt = stmt.where(Notification.is_read.is_(is_read))
    if channel is not None:
        stmt = stmt.where(Notification.channel == channel)

    if cursor is not None:
        c_created_at, c_id = _decode_cursor(cursor)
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
        next_cursor = _encode_cursor(last.created_at, last.id)
    return rows, next_cursor


def get_user_notification_for_update(
    session: Session,
    *,
    notification_id: uuid.UUID,
    user_id: uuid.UUID,
) -> Notification | None:
    """Lock and fetch a Notification belonging to user_id."""
    return session.scalar(
        select(Notification)
        .where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
        .with_for_update()
    )


def mark_all_read(
    session: Session,
    *,
    user_id: uuid.UUID,
    now: datetime,
) -> int:
    """Mark all unread notifications for user_id as read."""
    unread = list(
        session.scalars(
            select(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
            .with_for_update()
        ).all()
    )
    for notif in unread:
        notif.is_read = True
        notif.read_at = now
    session.flush()
    return len(unread)
