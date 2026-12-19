"""Repository helpers for configurable PIN serviceability persistence."""

from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.serviceability import ServiceablePincode


def get_by_id(session: Session, *, pincode_id: uuid.UUID) -> ServiceablePincode | None:
    """Fetch a configured PIN code record by primary key."""
    return session.get(ServiceablePincode, pincode_id)


def get_by_pincode(session: Session, *, pincode: str) -> ServiceablePincode | None:
    """Fetch a configured PIN code record by 6-digit PIN code."""
    stmt = select(ServiceablePincode).where(ServiceablePincode.pincode == pincode)
    return session.scalar(stmt)


def get_active_by_pincode(session: Session, *, pincode: str) -> ServiceablePincode | None:
    """Fetch an active serviceable PIN code record by 6-digit PIN code."""
    stmt = select(ServiceablePincode).where(
        ServiceablePincode.pincode == pincode,
        ServiceablePincode.is_active.is_(True),
    )
    return session.scalar(stmt)


def list_pincodes(
    session: Session,
    *,
    is_active: bool | None = None,
    query: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[ServiceablePincode], int]:
    """List configured PIN codes with optional status/search filters and pagination."""
    filters = []
    if is_active is not None:
        filters.append(ServiceablePincode.is_active.is_(is_active))
    if query is not None and query.strip():
        escaped_q = query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped_q}%"
        filters.append(
            or_(
                ServiceablePincode.pincode.ilike(pattern, escape="\\"),
                ServiceablePincode.city.ilike(pattern, escape="\\"),
                ServiceablePincode.state.ilike(pattern, escape="\\"),
            )
        )

    count_stmt = select(func.count(ServiceablePincode.id)).where(*filters)
    total_count = int(session.scalar(count_stmt) or 0)

    items_stmt = (
        select(ServiceablePincode)
        .where(*filters)
        .order_by(ServiceablePincode.pincode.asc())
        .limit(limit)
        .offset(offset)
    )
    items = list(session.scalars(items_stmt).all())
    return items, total_count


def create_pincode(
    session: Session,
    *,
    pincode: str,
    city: str,
    state: str,
    is_active: bool,
    min_order_minor: int,
    delivery_fee_minor: int,
    notes: str | None,
) -> ServiceablePincode:
    """Insert a new serviceable PIN code record into the current session."""
    record = ServiceablePincode(
        pincode=pincode,
        city=city,
        state=state,
        is_active=is_active,
        min_order_minor=min_order_minor,
        delivery_fee_minor=delivery_fee_minor,
        notes=notes,
    )
    session.add(record)
    return record


def delete_pincode(session: Session, record: ServiceablePincode) -> None:
    """Delete a configured serviceable PIN code record from the current session."""
    session.delete(record)
