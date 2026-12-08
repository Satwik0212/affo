"""Durable, sanitized, transaction-safe audit event service."""

from __future__ import annotations

import logging
import uuid
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, ValidationDomainError
from app.core.logging import redact_sensitive_text
from app.core.request_context import get_request_id
from app.models.audit_event import AuditEvent
from app.repositories import audit as audit_repo
from app.schemas.audit_notifications import AdminAuditEventItem
from app.schemas.common import PaginatedList

logger = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")

_SENSITIVE_KEY_SUBSTRINGS = (
    "password",
    "passwd",
    "secret",
    "token",
    "api_key",
    "apikey",
    "authorization",
    "cookie",
    "session",
    "otp",
    "pin",
    "hash",
    "credential",
    "phone",
    "email",
    "address",
    "line1",
    "pincode",
)


def _is_sensitive_key(key: str) -> bool:
    lower = key.lower()
    return any(sub in lower for sub in _SENSITIVE_KEY_SUBSTRINGS)


def _sanitize_value(value: Any) -> Any:
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for k, v in value.items():
            key_str = str(k)
            if _is_sensitive_key(key_str):
                sanitized[key_str] = "[REDACTED]"
            else:
                sanitized[key_str] = _sanitize_value(v)
        return sanitized
    if isinstance(value, list):
        return [_sanitize_value(item) for item in value]
    if isinstance(value, str):
        return redact_sensitive_text(value)
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return str(value)


def sanitize_audit_payload(payload: dict[str, Any] | None) -> dict[str, Any]:
    """Scrub secrets, tokens, and unnecessary PII from audit metadata."""
    if not payload:
        return {}
    result = _sanitize_value(payload)
    return result if isinstance(result, dict) else {}


def _to_audit_item(event: AuditEvent) -> AdminAuditEventItem:
    payload = dict(event.payload) if isinstance(event.payload, dict) else {}
    req_id = payload.get("request_id")
    return AdminAuditEventItem(
        id=str(event.id),
        actor_user_id=str(event.actor_user_id) if event.actor_user_id is not None else None,
        action=event.action,
        entity_type=event.entity_type,
        entity_id=event.entity_id,
        request_id=str(req_id) if req_id is not None else None,
        payload=payload,
        created_at=event.created_at,
    )


def record_audit_event(
    session: Session,
    *,
    actor_user_id: uuid.UUID | None,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    payload: dict[str, Any] | None = None,
    request_id: str | None = None,
    idempotency_key: str | None = None,
) -> AuditEvent:
    """Record a sanitized audit event, deduplicating retries via idempotency_key."""
    clean_action = action.strip()
    clean_entity_type = entity_type.strip()
    if not clean_action or not clean_entity_type:
        raise ValidationDomainError("Audit action and entity_type must be non-empty.")

    if idempotency_key is not None and idempotency_key.strip():
        existing = audit_repo.find_audit_event_by_idempotency(
            session,
            action=clean_action,
            entity_type=clean_entity_type,
            idempotency_key=idempotency_key.strip(),
        )
        if existing is not None:
            return existing

    sanitized = sanitize_audit_payload(payload)
    effective_request_id = request_id or get_request_id()
    if effective_request_id:
        sanitized["request_id"] = effective_request_id
    if idempotency_key is not None and idempotency_key.strip():
        sanitized["idempotency_key"] = idempotency_key.strip()

    return audit_repo.create_audit_event(
        session,
        actor_user_id=actor_user_id,
        action=clean_action,
        entity_type=clean_entity_type,
        entity_id=entity_id,
        payload=sanitized,
    )


def record_audit_event_safe(
    session: Session,
    *,
    actor_user_id: uuid.UUID | None,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    payload: dict[str, Any] | None = None,
    request_id: str | None = None,
    idempotency_key: str | None = None,
) -> AuditEvent | None:
    """Record an audit event inside a savepoint so failures do not roll back business work."""
    try:
        with session.begin_nested():
            return record_audit_event(
                session,
                actor_user_id=actor_user_id,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                payload=payload,
                request_id=request_id,
                idempotency_key=idempotency_key,
            )
    except (SQLAlchemyError, ValidationDomainError) as exc:
        logger.warning("Non-fatal audit_event persistence failure: %s", exc)
        return None


def list_audit_events(
    session: Session,
    *,
    actor_user_id: uuid.UUID | None = None,
    action: str | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    cursor: str | None = None,
    limit: int = 20,
) -> PaginatedList[AdminAuditEventItem]:
    """List paginated audit events with optional IST date filters."""
    if start_date is not None and end_date is not None and start_date > end_date:
        raise ValidationDomainError(
            "start_date cannot be after end_date.",
            fields=[{"field": "start_date", "message": "Must be on or before end_date."}],
        )

    start_dt = datetime.combine(start_date, time.min, tzinfo=IST) if start_date else None
    end_dt_excl = (
        datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=IST)
        if end_date
        else None
    )

    rows, next_cursor = audit_repo.list_audit_events(
        session,
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        start_dt=start_dt,
        end_dt_exclusive=end_dt_excl,
        cursor=cursor,
        limit=limit,
    )
    return PaginatedList(
        items=[_to_audit_item(row) for row in rows],
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )


def get_audit_event(session: Session, *, event_id: uuid.UUID) -> AdminAuditEventItem:
    """Fetch a single sanitized audit event or raise 404."""
    event = audit_repo.get_audit_event_by_id(session, event_id)
    if event is None:
        raise NotFoundError(f"Audit event {event_id} was not found.")
    return _to_audit_item(event)
