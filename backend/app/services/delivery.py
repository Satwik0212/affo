"""Domain service for configurable delivery slots, cutoff checks, and capacity locking."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any
from urllib.parse import quote
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, ValidationDomainError
from app.models.delivery_slot import DeliverySlot
from app.models.order import Order
from app.repositories import delivery as delivery_repo
from app.repositories import orders as orders_repo
from app.schemas.common import PaginatedList
from app.schemas.delivery import (
    AdminDeliveryDispatchMessageResponse,
    AdminDeliverySlotCreate,
    AdminDeliverySlotResponse,
    AdminDeliverySlotUpdate,
    AvailableDeliverySlotsResponse,
    DeliverySlotPublicResponse,
)
from app.services import audit as audit_service

IST_TIMEZONE = ZoneInfo("Asia/Kolkata")


def _now_ist(now_utc: datetime | None = None) -> datetime:
    if now_utc is None:
        return datetime.now(UTC).astimezone(IST_TIMEZONE)
    if now_utc.tzinfo is None:
        return now_utc.replace(tzinfo=UTC).astimezone(IST_TIMEZONE)
    return now_utc.astimezone(IST_TIMEZONE)


def is_slot_open_for_booking(
    slot: DeliverySlot,
    *,
    now_utc: datetime | None = None,
) -> bool:
    """Return True if slot is active, has remaining capacity, and is within Asia/Kolkata cutoff."""
    if not slot.is_active or slot.reserved_count >= slot.capacity:
        return False

    now_ist = _now_ist(now_utc)
    today_ist = now_ist.date()
    if slot.slot_date < today_ist:
        return False
    if slot.slot_date == today_ist and now_ist.time() >= slot.cutoff_time:
        return False
    return True


def list_available_slots(
    session: Session,
    *,
    slot_date: date | None = None,
    now_utc: datetime | None = None,
) -> AvailableDeliverySlotsResponse:
    """List open delivery slots for customers within Asia/Kolkata cutoff and capacity."""
    today_ist = _now_ist(now_utc).date()
    candidates = delivery_repo.list_candidate_available_slots(
        session,
        min_date=today_ist,
        slot_date=slot_date,
    )
    open_slots = [
        DeliverySlotPublicResponse.model_validate(slot)
        for slot in candidates
        if is_slot_open_for_booking(slot, now_utc=now_utc)
    ]
    return AvailableDeliverySlotsResponse(
        timezone="Asia/Kolkata",
        slots=open_slots,
    )


def list_admin_slots(
    session: Session,
    *,
    slot_date: date | None = None,
    is_active: bool | None = None,
    limit: int = 20,
    offset: int = 0,
) -> PaginatedList[AdminDeliverySlotResponse]:
    """List configured delivery slots for admin management."""
    items, total_count = delivery_repo.list_admin_slots(
        session,
        slot_date=slot_date,
        is_active=is_active,
        limit=limit,
        offset=offset,
    )
    has_more = (offset + len(items)) < total_count
    next_cursor = str(offset + len(items)) if has_more else None
    return PaginatedList[AdminDeliverySlotResponse](
        items=[AdminDeliverySlotResponse.model_validate(item) for item in items],
        next_cursor=next_cursor,
        has_more=has_more,
        total_count=total_count,
    )


def create_admin_slot(
    session: Session,
    *,
    actor_user_id: uuid.UUID,
    payload: AdminDeliverySlotCreate,
) -> AdminDeliverySlotResponse:
    """Create a new delivery slot configuration with audit logging."""
    record = delivery_repo.create_slot(
        session,
        slot_date=payload.slot_date,
        label=payload.label,
        start_time=payload.start_time,
        end_time=payload.end_time,
        cutoff_time=payload.cutoff_time,
        capacity=payload.capacity,
        is_active=payload.is_active,
        notes=payload.notes,
    )
    session.flush()
    audit_service.record_audit_event(
        session,
        actor_user_id=actor_user_id,
        action="delivery.slot.created",
        entity_type="delivery_slot",
        entity_id=str(record.id),
        payload={
            "slot_date": record.slot_date.isoformat(),
            "label": record.label,
            "start_time": record.start_time.isoformat(),
            "end_time": record.end_time.isoformat(),
            "cutoff_time": record.cutoff_time.isoformat(),
            "capacity": record.capacity,
            "is_active": record.is_active,
        },
    )
    session.commit()
    session.refresh(record)
    return AdminDeliverySlotResponse.model_validate(record)


def update_admin_slot(
    session: Session,
    *,
    actor_user_id: uuid.UUID,
    slot_id: uuid.UUID,
    payload: AdminDeliverySlotUpdate,
) -> AdminDeliverySlotResponse:
    """Update an existing delivery slot configuration with audit logging."""
    record = delivery_repo.get_slot_for_update(session, slot_id=slot_id)
    if record is None:
        raise NotFoundError("Delivery slot not found.")

    changed_fields: dict[str, object] = {}
    if "slot_date" in payload.model_fields_set and payload.slot_date is not None:
        record.slot_date = payload.slot_date
        changed_fields["slot_date"] = payload.slot_date.isoformat()
    if "label" in payload.model_fields_set and payload.label is not None:
        record.label = payload.label
        changed_fields["label"] = payload.label
    if "start_time" in payload.model_fields_set and payload.start_time is not None:
        record.start_time = payload.start_time
        changed_fields["start_time"] = payload.start_time.isoformat()
    if "end_time" in payload.model_fields_set and payload.end_time is not None:
        record.end_time = payload.end_time
        changed_fields["end_time"] = payload.end_time.isoformat()
    if "cutoff_time" in payload.model_fields_set and payload.cutoff_time is not None:
        record.cutoff_time = payload.cutoff_time
        changed_fields["cutoff_time"] = payload.cutoff_time.isoformat()
    if "capacity" in payload.model_fields_set and payload.capacity is not None:
        if payload.capacity < record.reserved_count:
            raise ConflictError(
                "Slot capacity cannot be reduced below already reserved count."
            )
        record.capacity = payload.capacity
        changed_fields["capacity"] = payload.capacity
    if "is_active" in payload.model_fields_set and payload.is_active is not None:
        record.is_active = payload.is_active
        changed_fields["is_active"] = payload.is_active
    if "notes" in payload.model_fields_set:
        record.notes = payload.notes
        changed_fields["notes"] = payload.notes

    if record.start_time >= record.end_time:
        raise ValidationDomainError(
            "Invalid slot time window.",
            fields=[{"field": "start_time", "message": "start_time must be before end_time."}],
        )
    if record.cutoff_time > record.end_time:
        raise ValidationDomainError(
            "Invalid slot cutoff time.",
            fields=[{"field": "cutoff_time", "message": "cutoff_time must not be after end_time."}],
        )

    session.flush()
    audit_service.record_audit_event(
        session,
        actor_user_id=actor_user_id,
        action="delivery.slot.updated",
        entity_type="delivery_slot",
        entity_id=str(record.id),
        payload={"changes": changed_fields},
    )
    session.commit()
    session.refresh(record)
    return AdminDeliverySlotResponse.model_validate(record)


def delete_admin_slot(
    session: Session,
    *,
    actor_user_id: uuid.UUID,
    slot_id: uuid.UUID,
) -> None:
    """Delete a delivery slot configuration with audit logging."""
    record = delivery_repo.get_slot_for_update(session, slot_id=slot_id)
    if record is None:
        raise NotFoundError("Delivery slot not found.")
    if record.reserved_count > 0:
        raise ConflictError("Cannot delete a delivery slot with active reservations.")

    deleted_date = record.slot_date.isoformat()
    deleted_label = record.label
    delivery_repo.delete_slot(session, record)
    audit_service.record_audit_event(
        session,
        actor_user_id=actor_user_id,
        action="delivery.slot.deleted",
        entity_type="delivery_slot",
        entity_id=str(slot_id),
        payload={
            "slot_date": deleted_date,
            "label": deleted_label,
        },
    )
    session.commit()


def reserve_delivery_slot(
    session: Session,
    *,
    slot_id: uuid.UUID,
    now_utc: datetime | None = None,
    commit: bool = False,
) -> DeliverySlot:
    """Lock a delivery slot row with ``FOR UPDATE`` and reserve 1 unit of capacity."""
    slot = delivery_repo.get_slot_for_update(session, slot_id=slot_id)
    if slot is None:
        raise NotFoundError("Delivery slot not found.")
    if not slot.is_active:
        raise ConflictError("Delivery slot is not active.")

    now_ist = _now_ist(now_utc)
    today_ist = now_ist.date()
    if slot.slot_date < today_ist or (
        slot.slot_date == today_ist and now_ist.time() >= slot.cutoff_time
    ):
        raise ConflictError("Delivery slot booking cutoff has passed.")

    if slot.reserved_count >= slot.capacity:
        raise ConflictError("Delivery slot is full.")

    slot.reserved_count += 1
    session.flush()
    if commit:
        session.commit()
        session.refresh(slot)
    return slot


def release_delivery_slot(
    session: Session,
    *,
    slot_id: uuid.UUID,
    commit: bool = False,
) -> DeliverySlot:
    """Lock a delivery slot row with ``FOR UPDATE`` and release 1 unit of reserved capacity."""
    slot = delivery_repo.get_slot_for_update(session, slot_id=slot_id)
    if slot is None:
        raise NotFoundError("Delivery slot not found.")
    if slot.reserved_count <= 0:
        raise ConflictError("Delivery slot has no reserved capacity to release.")

    slot.reserved_count -= 1
    session.flush()
    if commit:
        session.commit()
        session.refresh(slot)
    return slot


_NON_DISPATCHABLE_ORDER_STATUSES = frozenset({"cancelled", "failed"})


def _format_minor_amount(amount_minor: int, currency: str) -> str:
    safe_currency = (currency or "INR").strip().upper() or "INR"
    return f"{safe_currency} {amount_minor / 100:.2f}"


def _format_address_lines(address_snapshot: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    recipient = str(address_snapshot.get("recipient_name") or "").strip()
    if recipient:
        lines.append(f"Recipient: {recipient}")
    phone = str(address_snapshot.get("phone") or "").strip()
    if phone:
        lines.append(f"Phone: {phone}")

    line1 = str(address_snapshot.get("line1") or "").strip()
    locality = str(address_snapshot.get("locality") or "").strip()
    street = ", ".join(part for part in (line1, locality) if part)
    if street:
        lines.append(f"Address: {street}")

    city = str(address_snapshot.get("city") or "").strip()
    pincode = str(address_snapshot.get("pincode") or "").strip()
    city_pin = " - ".join(part for part in (city, pincode) if part)
    if city_pin:
        lines.append(city_pin)

    delivery_note = str(address_snapshot.get("delivery_note") or "").strip()
    if delivery_note:
        lines.append(f"Note: {delivery_note}")

    return lines or ["No delivery address snapshot recorded."]


def format_whatsapp_dispatch_summary(order: Order) -> str:
    """Format a plain-text WhatsApp dispatch summary from an order and its snapshots."""
    currency = order.currency or "INR"
    lines = [
        f"Annapurna Delivery Dispatch - {order.order_number}",
        f"Order Status: {order.status.replace('_', ' ').title()}",
        "",
        "Delivery Details:",
        *_format_address_lines(order.address_snapshot or {}),
        "",
        "Items:",
    ]

    if order.items:
        for item in order.items:
            item_currency = item.currency or currency
            line_total_str = _format_minor_amount(item.line_total_minor, item_currency)
            lines.append(
                f"- {item.quantity}x {item.name_snapshot} ({item.unit_snapshot}) "
                f"[{item.sku_snapshot}] - {line_total_str}"
            )
    else:
        lines.append("- No items recorded.")

    lines.extend(
        [
            "",
            f"Payment: {order.payment_method.upper()} "
            f"({order.payment_status.replace('_', ' ').title()})",
            f"Order Total: {_format_minor_amount(order.total_minor, currency)}",
            f"Amount Due: {_format_minor_amount(order.amount_due_minor, currency)}",
        ]
    )
    return "\n".join(lines)


def generate_order_dispatch_message(
    session: Session,
    *,
    actor_user_id: uuid.UUID,
    order_id: uuid.UUID,
) -> AdminDeliveryDispatchMessageResponse:
    """Build a WhatsApp dispatch summary + wa.me share URL for an active order and audit it."""
    order = orders_repo.get_admin_order_by_id(session, order_id)
    if order is None:
        raise NotFoundError("Order not found.")

    if order.status in _NON_DISPATCHABLE_ORDER_STATUSES:
        raise ConflictError(
            f"Dispatch summary cannot be generated for {order.status} orders."
        )

    message_text = format_whatsapp_dispatch_summary(order)
    whatsapp_share_url = f"https://wa.me/?text={quote(message_text, safe='')}"
    generated_at = datetime.now(UTC)

    audit_service.record_audit_event(
        session,
        actor_user_id=actor_user_id,
        action="delivery.dispatch_message_generated",
        entity_type="order",
        entity_id=str(order.id),
        payload={
            "order_number": order.order_number,
            "order_status": order.status,
            "payment_method": order.payment_method,
            "payment_status": order.payment_status,
            "total_minor": order.total_minor,
            "amount_due_minor": order.amount_due_minor,
            "item_count": len(order.items),
        },
    )
    session.commit()

    return AdminDeliveryDispatchMessageResponse(
        order_id=order.id,
        order_number=order.order_number,
        order_status=order.status,
        payment_method=order.payment_method,
        payment_status=order.payment_status,
        currency=order.currency,
        total_minor=order.total_minor,
        amount_due_minor=order.amount_due_minor,
        message_text=message_text,
        whatsapp_share_url=whatsapp_share_url,
        generated_at=generated_at,
    )
