"""Repository helpers for configurable delivery slot persistence."""

from __future__ import annotations

import uuid
from datetime import date, time

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.delivery_slot import DeliverySlot


def get_slot_by_id(session: Session, *, slot_id: uuid.UUID) -> DeliverySlot | None:
    """Fetch a delivery slot by primary key."""
    return session.get(DeliverySlot, slot_id)


def get_slot_for_update(session: Session, *, slot_id: uuid.UUID) -> DeliverySlot | None:
    """Fetch a delivery slot with a row-level ``FOR UPDATE`` lock."""
    stmt = select(DeliverySlot).where(DeliverySlot.id == slot_id).with_for_update()
    return session.scalar(stmt)


def list_admin_slots(
    session: Session,
    *,
    slot_date: date | None = None,
    is_active: bool | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[DeliverySlot], int]:
    """List delivery slots for admin management with optional date/status filters."""
    filters = []
    if slot_date is not None:
        filters.append(DeliverySlot.slot_date == slot_date)
    if is_active is not None:
        filters.append(DeliverySlot.is_active.is_(is_active))

    count_stmt = select(func.count(DeliverySlot.id)).where(*filters)
    total_count = int(session.scalar(count_stmt) or 0)

    items_stmt = (
        select(DeliverySlot)
        .where(*filters)
        .order_by(DeliverySlot.slot_date.asc(), DeliverySlot.start_time.asc())
        .limit(limit)
        .offset(offset)
    )
    items = list(session.scalars(items_stmt).all())
    return items, total_count


def list_candidate_available_slots(
    session: Session,
    *,
    min_date: date,
    slot_date: date | None = None,
) -> list[DeliverySlot]:
    """List active delivery slots with remaining capacity on or after ``min_date``."""
    filters = [
        DeliverySlot.is_active.is_(True),
        DeliverySlot.reserved_count < DeliverySlot.capacity,
        DeliverySlot.slot_date >= min_date,
    ]
    if slot_date is not None:
        filters.append(DeliverySlot.slot_date == slot_date)

    stmt = (
        select(DeliverySlot)
        .where(*filters)
        .order_by(DeliverySlot.slot_date.asc(), DeliverySlot.start_time.asc())
    )
    return list(session.scalars(stmt).all())


def create_slot(
    session: Session,
    *,
    slot_date: date,
    label: str,
    start_time: time,
    end_time: time,
    cutoff_time: time,
    capacity: int,
    is_active: bool,
    notes: str | None,
) -> DeliverySlot:
    """Insert a new delivery slot record into the current session."""
    record = DeliverySlot(
        slot_date=slot_date,
        label=label,
        start_time=start_time,
        end_time=end_time,
        cutoff_time=cutoff_time,
        capacity=capacity,
        reserved_count=0,
        is_active=is_active,
        notes=notes,
    )
    session.add(record)
    return record


def delete_slot(session: Session, record: DeliverySlot) -> None:
    """Delete a delivery slot record from the current session."""
    session.delete(record)
