"""PostgreSQL repository for append-only audit events."""

from __future__ import annotations

import base64
import json
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ValidationDomainError
from app.models.audit_event import AuditEvent


def _encode_cursor(created_at: datetime, event_id: uuid.UUID) -> str:
    raw = json.dumps(
        {"created_at": created_at.isoformat(), "id": str(event_id)},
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


def create_audit_event(
    session: Session,
    *,
    actor_user_id: uuid.UUID | None,
    action: str,
    entity_type: str,
    entity_id: str | None,
    payload: dict[str, Any],
) -> AuditEvent:
    """Persist a new AuditEvent row."""
    event = AuditEvent(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload,
    )
    session.add(event)
    session.flush()
    return event


def find_audit_event_by_idempotency(
    session: Session,
    *,
    action: str,
    entity_type: str,
    idempotency_key: str,
) -> AuditEvent | None:
    """Find an existing audit event matching an idempotency_key in JSONB payload."""
    stmt = (
        select(AuditEvent)
        .where(
            AuditEvent.action == action,
            AuditEvent.entity_type == entity_type,
            AuditEvent.payload["idempotency_key"].astext == idempotency_key,
        )
        .order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc())
        .limit(1)
    )
    return session.scalar(stmt)


def get_audit_event_by_id(session: Session, event_id: uuid.UUID) -> AuditEvent | None:
    """Fetch a single AuditEvent by ID."""
    return session.get(AuditEvent, event_id)


def list_audit_events(
    session: Session,
    *,
    actor_user_id: uuid.UUID | None = None,
    action: str | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    start_dt: datetime | None = None,
    end_dt_exclusive: datetime | None = None,
    cursor: str | None = None,
    limit: int = 20,
) -> tuple[list[AuditEvent], str | None]:
    """List audit events with safe filtering and keyset cursor pagination."""
    stmt = select(AuditEvent)

    if actor_user_id is not None:
        stmt = stmt.where(AuditEvent.actor_user_id == actor_user_id)
    if action is not None and action.strip():
        stmt = stmt.where(AuditEvent.action == action.strip())
    if entity_type is not None and entity_type.strip():
        stmt = stmt.where(AuditEvent.entity_type == entity_type.strip())
    if entity_id is not None and entity_id.strip():
        stmt = stmt.where(AuditEvent.entity_id == entity_id.strip())
    if start_dt is not None:
        stmt = stmt.where(AuditEvent.created_at >= start_dt)
    if end_dt_exclusive is not None:
        stmt = stmt.where(AuditEvent.created_at < end_dt_exclusive)

    if cursor is not None:
        c_created_at, c_id = _decode_cursor(cursor)
        stmt = stmt.where(
            or_(
                AuditEvent.created_at < c_created_at,
                and_(AuditEvent.created_at == c_created_at, AuditEvent.id < c_id),
            )
        )

    stmt = stmt.order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc()).limit(limit + 1)
    rows = list(session.scalars(stmt).all())
    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        last = rows[-1]
        next_cursor = _encode_cursor(last.created_at, last.id)
    return rows, next_cursor
