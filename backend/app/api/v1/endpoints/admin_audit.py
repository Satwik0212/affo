"""Admin audit event inspection endpoints."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.errors import ValidationDomainError
from app.db.session import get_db
from app.models.user import User
from app.schemas.audit_notifications import AdminAuditEventItem
from app.schemas.common import PaginatedList
from app.services import audit as audit_service

router = APIRouter(prefix="/admin/audit-events", tags=["admin-audit"])


def _parse_uuid(raw_id: str, *, field: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw_id)
    except ValueError as exc:
        raise ValidationDomainError(
            f"Invalid {field}.",
            fields=[{"field": field, "message": "Must be a valid UUID."}],
        ) from exc


@router.get("", response_model=PaginatedList[AdminAuditEventItem])
def get_admin_audit_events(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    actor_user_id: Annotated[str | None, Query()] = None,
    action: Annotated[str | None, Query(max_length=120)] = None,
    entity_type: Annotated[str | None, Query(max_length=64)] = None,
    entity_id: Annotated[str | None, Query(max_length=120)] = None,
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedList[AdminAuditEventItem]:
    """List paginated, sanitized audit events for administrative review."""
    parsed_actor = (
        _parse_uuid(actor_user_id, field="actor_user_id")
        if actor_user_id is not None
        else None
    )
    return audit_service.list_audit_events(
        db,
        actor_user_id=parsed_actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        start_date=start_date,
        end_date=end_date,
        cursor=cursor,
        limit=limit,
    )


@router.get("/{event_id}", response_model=AdminAuditEventItem)
def get_admin_audit_event(
    event_id: str,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminAuditEventItem:
    """Retrieve a single audit event by ID."""
    parsed_id = _parse_uuid(event_id, field="event_id")
    return audit_service.get_audit_event(db, event_id=parsed_id)
