"""Domain service for configurable PIN serviceability checks and admin CRUD."""

from __future__ import annotations

import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, ValidationDomainError
from app.repositories import serviceability as serviceability_repo
from app.schemas.common import PaginatedList
from app.schemas.serviceability import (
    AdminServiceablePincodeCreate,
    AdminServiceablePincodeResponse,
    AdminServiceablePincodeUpdate,
    ServiceabilityCheckResponse,
    normalize_pincode,
)
from app.services import audit as audit_service


def check_pincode_serviceability(
    session: Session,
    *,
    pincode: str,
) -> ServiceabilityCheckResponse:
    """Evaluate PIN serviceability fail-closed from configured active PIN records."""
    try:
        clean_pincode = normalize_pincode(pincode)
    except ValueError as exc:
        raise ValidationDomainError(
            "Invalid PIN code format.",
            fields=[{"field": "pincode", "message": str(exc)}],
        ) from exc

    record = serviceability_repo.get_active_by_pincode(session, pincode=clean_pincode)
    if record is None:
        return ServiceabilityCheckResponse(
            pincode=clean_pincode,
            serviceable=False,
            available_slots=[],
        )

    return ServiceabilityCheckResponse(
        pincode=record.pincode,
        serviceable=True,
        city=record.city,
        state=record.state,
        min_order_minor=record.min_order_minor,
        delivery_fee_minor=record.delivery_fee_minor,
        notes=record.notes,
        available_slots=[],
    )


def list_admin_pincodes(
    session: Session,
    *,
    is_active: bool | None = None,
    query: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> PaginatedList[AdminServiceablePincodeResponse]:
    """List configured PIN codes for admin management."""
    items, total_count = serviceability_repo.list_pincodes(
        session,
        is_active=is_active,
        query=query,
        limit=limit,
        offset=offset,
    )
    has_more = (offset + len(items)) < total_count
    next_cursor = str(offset + len(items)) if has_more else None
    return PaginatedList[AdminServiceablePincodeResponse](
        items=[AdminServiceablePincodeResponse.model_validate(item) for item in items],
        next_cursor=next_cursor,
        has_more=has_more,
        total_count=total_count,
    )


def create_admin_pincode(
    session: Session,
    *,
    actor_user_id: uuid.UUID,
    payload: AdminServiceablePincodeCreate,
) -> AdminServiceablePincodeResponse:
    """Create a new configurable serviceable PIN code with audit logging."""
    existing = serviceability_repo.get_by_pincode(session, pincode=payload.pincode)
    if existing is not None:
        raise ConflictError("PIN code is already configured.")

    record = serviceability_repo.create_pincode(
        session,
        pincode=payload.pincode,
        city=payload.city,
        state=payload.state,
        is_active=payload.is_active,
        min_order_minor=payload.min_order_minor,
        delivery_fee_minor=payload.delivery_fee_minor,
        notes=payload.notes,
    )
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError("PIN code is already configured.") from exc

    audit_service.record_audit_event(
        session,
        actor_user_id=actor_user_id,
        action="serviceability.pincode.created",
        entity_type="serviceable_pincode",
        entity_id=str(record.id),
        payload={
            "pincode": record.pincode,
            "city": record.city,
            "state": record.state,
            "is_active": record.is_active,
            "min_order_minor": record.min_order_minor,
            "delivery_fee_minor": record.delivery_fee_minor,
        },
    )
    session.commit()
    session.refresh(record)
    return AdminServiceablePincodeResponse.model_validate(record)


def update_admin_pincode(
    session: Session,
    *,
    actor_user_id: uuid.UUID,
    pincode_id: uuid.UUID,
    payload: AdminServiceablePincodeUpdate,
) -> AdminServiceablePincodeResponse:
    """Update or toggle an existing serviceable PIN code with audit logging."""
    record = serviceability_repo.get_by_id(session, pincode_id=pincode_id)
    if record is None:
        raise NotFoundError("Serviceable PIN code not found.")

    changed_fields: dict[str, object] = {}
    if "city" in payload.model_fields_set and payload.city is not None:
        record.city = payload.city
        changed_fields["city"] = payload.city
    if "state" in payload.model_fields_set and payload.state is not None:
        record.state = payload.state
        changed_fields["state"] = payload.state
    if "is_active" in payload.model_fields_set and payload.is_active is not None:
        record.is_active = payload.is_active
        changed_fields["is_active"] = payload.is_active
    if "min_order_minor" in payload.model_fields_set and payload.min_order_minor is not None:
        record.min_order_minor = payload.min_order_minor
        changed_fields["min_order_minor"] = payload.min_order_minor
    if "delivery_fee_minor" in payload.model_fields_set and payload.delivery_fee_minor is not None:
        record.delivery_fee_minor = payload.delivery_fee_minor
        changed_fields["delivery_fee_minor"] = payload.delivery_fee_minor
    if "notes" in payload.model_fields_set:
        record.notes = payload.notes
        changed_fields["notes"] = payload.notes

    session.flush()
    audit_service.record_audit_event(
        session,
        actor_user_id=actor_user_id,
        action="serviceability.pincode.updated",
        entity_type="serviceable_pincode",
        entity_id=str(record.id),
        payload={
            "pincode": record.pincode,
            "changes": changed_fields,
        },
    )
    session.commit()
    session.refresh(record)
    return AdminServiceablePincodeResponse.model_validate(record)


def delete_admin_pincode(
    session: Session,
    *,
    actor_user_id: uuid.UUID,
    pincode_id: uuid.UUID,
) -> None:
    """Delete a configured serviceable PIN code with audit logging."""
    record = serviceability_repo.get_by_id(session, pincode_id=pincode_id)
    if record is None:
        raise NotFoundError("Serviceable PIN code not found.")

    deleted_pincode = record.pincode
    deleted_city = record.city
    serviceability_repo.delete_pincode(session, record)
    audit_service.record_audit_event(
        session,
        actor_user_id=actor_user_id,
        action="serviceability.pincode.deleted",
        entity_type="serviceable_pincode",
        entity_id=str(pincode_id),
        payload={
            "pincode": deleted_pincode,
            "city": deleted_city,
        },
    )
    session.commit()
