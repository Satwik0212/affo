"""Admin customer directory, detail, and status persistence repository."""

from __future__ import annotations

import base64
import json
import uuid
from datetime import datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ValidationDomainError
from app.models.audit_event import AuditEvent
from app.models.deletion_request import DeletionRequest
from app.models.order import Order
from app.models.user import User
from app.models.user_session import UserSession


def _encode_cursor(created_at: datetime, user_id: uuid.UUID) -> str:
    raw = json.dumps(
        {"created_at": created_at.isoformat(), "id": str(user_id)},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict) or "created_at" not in data or "id" not in data:
            raise ValueError("Missing cursor keys.")
        return datetime.fromisoformat(str(data["created_at"])), uuid.UUID(str(data["id"]))
    except Exception as exc:
        raise ValidationDomainError(
            "Invalid pagination cursor.",
            fields=[{"field": "cursor", "message": "Malformed cursor."}],
        ) from exc


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_customers(
    session: Session,
    *,
    query: str | None = None,
    status: str | None = None,
    cursor: str | None = None,
    limit: int = 20,
) -> tuple[list[User], str | None]:
    """List customer accounts with keyset cursor pagination and safe field search."""
    stmt = select(User).where(User.role == "customer")

    if status is not None:
        stmt = stmt.where(User.status == status)

    if query is not None:
        clean_q = query.strip()
        if clean_q:
            pattern = f"%{_escape_like(clean_q)}%"
            stmt = stmt.where(
                or_(
                    User.name.ilike(pattern, escape="\\"),
                    User.phone.ilike(pattern, escape="\\"),
                    User.email.ilike(pattern, escape="\\"),
                )
            )

    if cursor is not None:
        c_created_at, c_id = _decode_cursor(cursor)
        stmt = stmt.where(
            or_(
                User.created_at < c_created_at,
                and_(User.created_at == c_created_at, User.id < c_id),
            )
        )

    stmt = stmt.order_by(User.created_at.desc(), User.id.desc()).limit(limit + 1)
    rows = list(session.scalars(stmt).all())
    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        last = rows[-1]
        next_cursor = _encode_cursor(last.created_at, last.id)
    return rows, next_cursor


def get_customer_by_id(session: Session, customer_id: uuid.UUID) -> User | None:
    """Fetch a customer User record by ID (excludes non-customer roles)."""
    return session.scalar(
        select(User).where(User.id == customer_id, User.role == "customer")
    )


def get_customer_for_update(session: Session, customer_id: uuid.UUID) -> User | None:
    """Lock and fetch a customer User record using FOR UPDATE."""
    return session.scalar(
        select(User)
        .where(User.id == customer_id, User.role == "customer")
        .with_for_update()
    )


def count_customer_orders(session: Session, customer_id: uuid.UUID) -> int:
    """Count total orders placed by a customer."""
    count = session.execute(
        select(func.count(Order.id)).where(Order.user_id == customer_id)
    ).scalar_one()
    return int(count or 0)


def list_customer_deletion_requests(
    session: Session,
    customer_id: uuid.UUID,
) -> list[DeletionRequest]:
    """Return deletion requests for a customer ordered newest-first."""
    stmt = (
        select(DeletionRequest)
        .where(DeletionRequest.user_id == customer_id)
        .order_by(DeletionRequest.submitted_at.desc(), DeletionRequest.id.desc())
    )
    return list(session.scalars(stmt).all())


def get_deletion_request_for_update(
    session: Session,
    *,
    customer_id: uuid.UUID,
    request_id: uuid.UUID,
) -> DeletionRequest | None:
    """Lock and fetch a DeletionRequest belonging to a customer."""
    return session.scalar(
        select(DeletionRequest)
        .where(
            DeletionRequest.id == request_id,
            DeletionRequest.user_id == customer_id,
        )
        .with_for_update()
    )


def revoke_active_sessions(
    session: Session,
    *,
    user_id: uuid.UUID,
    now: datetime,
) -> int:
    """Revoke all active sessions for a user and return count revoked."""
    active_sessions = list(
        session.scalars(
            select(UserSession).where(
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
            )
        ).all()
    )
    for user_session in active_sessions:
        user_session.revoked_at = now
    return len(active_sessions)


def add_audit_event(
    session: Session,
    *,
    actor_user_id: uuid.UUID,
    action: str,
    entity_type: str,
    entity_id: str,
    payload: dict[str, object],
) -> AuditEvent:
    """Append an operational AuditEvent row."""
    event = AuditEvent(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload,
    )
    session.add(event)
    return event
