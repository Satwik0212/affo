"""Secure, streaming CSV and ZIP export service for administrative datasets."""

from __future__ import annotations

import csv
import io
import json
import uuid
import zipfile
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ValidationDomainError
from app.models.audit_event import AuditEvent
from app.models.category import Category
from app.models.delivery_slot import DeliverySlot
from app.models.inventory import InventoryBalance
from app.models.notification import Notification
from app.models.order import Order
from app.models.product import Product
from app.models.product_variant import ProductVariant
from app.models.serviceability import ServiceablePincode
from app.models.user import User
from app.services.audit import record_audit_event_safe, sanitize_audit_payload
from app.services.reports import resolve_ist_date_range, sanitize_csv_cell

UTF8_BOM = "\ufeff"
STREAM_CHUNK_SIZE = 500


@dataclass(frozen=True)
class ExportSpec:
    """Definition of a single CSV export dataset."""

    export_type: str
    filename: str
    headers: tuple[str, ...]


def _format_iso_ts(dt: datetime | None) -> str:
    if dt is None:
        return ""
    aware = dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)
    return aware.isoformat()


def _format_minor_display(amount_minor: int | None) -> str:
    if amount_minor is None:
        return ""
    return f"{amount_minor / 100:.2f}"


def _encode_csv_row(writer: csv.writer, buf: io.StringIO, row: list[object]) -> str:
    sanitized = [
        value
        if isinstance(value, (int, float)) and not isinstance(value, bool)
        else sanitize_csv_cell(value)
        for value in row
    ]
    writer.writerow(sanitized)
    text = buf.getvalue()
    buf.seek(0)
    buf.truncate(0)
    return text


def _parse_optional_uuid(raw_id: str | None, *, field: str) -> uuid.UUID | None:
    if raw_id is None or not raw_id.strip():
        return None
    try:
        return uuid.UUID(raw_id.strip())
    except ValueError as exc:
        raise ValidationDomainError(
            f"Invalid {field}.",
            fields=[{"field": field, "message": "Must be a valid UUID."}],
        ) from exc


def _record_export_audit(
    db: Session,
    *,
    admin_user_id: uuid.UUID,
    export_type: str,
    filters: dict[str, Any],
    row_count: int,
    extra: dict[str, Any] | None = None,
) -> None:
    payload: dict[str, Any] = {
        "export_type": export_type,
        "admin_user_id": str(admin_user_id),
        "timestamp": datetime.now(UTC).isoformat(),
        "filters": {k: v for k, v in filters.items() if v is not None},
        "row_count": row_count,
    }
    if extra:
        payload.update(extra)
    record_audit_event_safe(
        db,
        actor_user_id=admin_user_id,
        action="admin.export",
        entity_type="export",
        entity_id=export_type,
        payload=payload,
    )
    db.commit()


def _stream_csv(
    db: Session,
    *,
    spec: ExportSpec,
    admin_user_id: uuid.UUID,
    filters: dict[str, Any],
    row_iter_factory: Callable[[], Iterator[list[object]]],
) -> Iterator[bytes]:
    """Stream UTF-8 BOM + CSV rows in bounded chunks and record an audit event."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    row_count = 0

    def _gen() -> Iterator[bytes]:
        nonlocal row_count
        yield UTF8_BOM.encode("utf-8")
        yield _encode_csv_row(writer, buf, list(spec.headers)).encode("utf-8")

        chunk_parts: list[str] = []
        for row in row_iter_factory():
            row_count += 1
            chunk_parts.append(_encode_csv_row(writer, buf, row))
            if len(chunk_parts) >= STREAM_CHUNK_SIZE:
                yield "".join(chunk_parts).encode("utf-8")
                chunk_parts.clear()

        if chunk_parts:
            yield "".join(chunk_parts).encode("utf-8")
            chunk_parts.clear()

        _record_export_audit(
            db,
            admin_user_id=admin_user_id,
            export_type=spec.export_type,
            filters=filters,
            row_count=row_count,
        )

    return _gen()


def _collect_csv_bytes(
    spec: ExportSpec,
    rows: Iterator[list[object]],
) -> tuple[bytes, int]:
    """Build UTF-8 BOM CSV bytes for inclusion inside the ZIP archive."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    out = io.BytesIO()
    out.write(UTF8_BOM.encode("utf-8"))
    out.write(_encode_csv_row(writer, buf, list(spec.headers)).encode("utf-8"))
    count = 0
    for row in rows:
        count += 1
        out.write(_encode_csv_row(writer, buf, row).encode("utf-8"))
    return out.getvalue(), count


# ---------------------------------------------------------------------------
# 1. Products
# ---------------------------------------------------------------------------

PRODUCTS_SPEC = ExportSpec(
    export_type="products",
    filename="products.csv",
    headers=(
        "product_id",
        "product_name",
        "slug",
        "category_id",
        "category_name",
        "status",
        "is_featured",
        "variant_id",
        "sku",
        "variant_label",
        "unit",
        "price_minor",
        "compare_at_price_minor",
        "currency",
        "price_display",
        "compare_at_price_display",
        "variant_is_active",
        "created_at",
        "updated_at",
    ),
)


def _iter_product_rows(
    db: Session,
    *,
    category_id: uuid.UUID | None = None,
    status: str | None = None,
    q: str | None = None,
) -> Iterator[list[object]]:
    stmt: Select[Any] = (
        select(Product, Category, ProductVariant)
        .join(Category, Category.id == Product.category_id)
        .outerjoin(ProductVariant, ProductVariant.product_id == Product.id)
        .order_by(Product.created_at.desc(), Product.id.asc(), ProductVariant.sort_order.asc())
    )
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if status is not None and status.strip():
        stmt = stmt.where(Product.status == status.strip())
    if q is not None and q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Product.name.ilike(term),
                Product.slug.ilike(term),
                ProductVariant.sku.ilike(term),
            )
        )

    for product, category, variant in db.execute(
        stmt.execution_options(yield_per=STREAM_CHUNK_SIZE)
    ):
        compare_minor = (
            variant.compare_at_price_minor
            if (variant and variant.compare_at_price_minor is not None)
            else ""
        )
        yield [
            str(product.id),
            product.name,
            product.slug,
            str(category.id),
            category.name,
            product.status,
            str(product.is_featured).lower(),
            str(variant.id) if variant else "",
            variant.sku if variant else "",
            variant.label if variant else "",
            variant.unit if variant else "",
            variant.price_minor if variant else "",
            compare_minor,
            variant.currency if variant else "",
            _format_minor_display(variant.price_minor) if variant else "",
            _format_minor_display(variant.compare_at_price_minor) if variant else "",
            str(variant.is_active).lower() if variant else "",
            _format_iso_ts(product.created_at),
            _format_iso_ts(product.updated_at),
        ]


# ---------------------------------------------------------------------------
# 2. Inventory
# ---------------------------------------------------------------------------

INVENTORY_SPEC = ExportSpec(
    export_type="inventory",
    filename="inventory.csv",
    headers=(
        "variant_id",
        "product_id",
        "product_name",
        "sku",
        "variant_label",
        "unit",
        "category_name",
        "on_hand",
        "reserved",
        "available",
        "variant_is_active",
        "updated_at",
    ),
)


def _iter_inventory_rows(
    db: Session,
    *,
    product_id: uuid.UUID | None = None,
    category_id: uuid.UUID | None = None,
    low_stock_only: bool = False,
    q: str | None = None,
) -> Iterator[list[object]]:
    stmt: Select[Any] = (
        select(ProductVariant, Product, Category, InventoryBalance)
        .join(Product, Product.id == ProductVariant.product_id)
        .join(Category, Category.id == Product.category_id)
        .outerjoin(InventoryBalance, InventoryBalance.variant_id == ProductVariant.id)
        .order_by(Product.name.asc(), ProductVariant.sort_order.asc(), ProductVariant.id.asc())
    )
    if product_id is not None:
        stmt = stmt.where(Product.id == product_id)
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if low_stock_only:
        on_hand_expr = func.coalesce(InventoryBalance.on_hand, 0)
        reserved_expr = func.coalesce(InventoryBalance.reserved, 0)
        stmt = stmt.where((on_hand_expr - reserved_expr) <= 5)
    if q is not None and q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Product.name.ilike(term), ProductVariant.sku.ilike(term)))

    for variant, product, category, balance in db.execute(
        stmt.execution_options(yield_per=STREAM_CHUNK_SIZE)
    ):
        on_hand = balance.on_hand if balance else 0
        reserved = balance.reserved if balance else 0
        available = max(0, on_hand - reserved)
        yield [
            str(variant.id),
            str(product.id),
            product.name,
            variant.sku,
            variant.label,
            variant.unit,
            category.name,
            on_hand,
            reserved,
            available,
            str(variant.is_active).lower(),
            _format_iso_ts(balance.updated_at if balance else variant.updated_at),
        ]


# ---------------------------------------------------------------------------
# 3. Customers (excludes passwords, hashes, sessions, tokens)
# ---------------------------------------------------------------------------

CUSTOMERS_SPEC = ExportSpec(
    export_type="customers",
    filename="customers.csv",
    headers=(
        "customer_id",
        "name",
        "phone",
        "email",
        "status",
        "phone_verified_at",
        "email_verified_at",
        "created_at",
        "updated_at",
    ),
)


def _iter_customer_rows(
    db: Session,
    *,
    q: str | None = None,
    status: str | None = None,
) -> Iterator[list[object]]:
    stmt: Select[tuple[User]] = (
        select(User)
        .where(User.role == "customer")
        .order_by(User.created_at.desc(), User.id.asc())
    )
    if status is not None and status.strip():
        stmt = stmt.where(User.status == status.strip())
    if q is not None and q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                User.name.ilike(term),
                User.phone.ilike(term),
                User.email.ilike(term),
            )
        )

    for user in db.scalars(stmt.execution_options(yield_per=STREAM_CHUNK_SIZE)):
        yield [
            str(user.id),
            user.name,
            user.phone,
            user.email or "",
            user.status,
            _format_iso_ts(user.phone_verified_at),
            _format_iso_ts(user.email_verified_at),
            _format_iso_ts(user.created_at),
            _format_iso_ts(user.updated_at),
        ]


# ---------------------------------------------------------------------------
# 4. Orders
# ---------------------------------------------------------------------------

ORDERS_SPEC = ExportSpec(
    export_type="orders",
    filename="orders.csv",
    headers=(
        "order_id",
        "order_number",
        "customer_id",
        "order_status",
        "payment_status",
        "payment_method",
        "currency",
        "subtotal_minor",
        "subtotal_display",
        "discount_minor",
        "discount_display",
        "delivery_fee_minor",
        "delivery_fee_display",
        "tax_minor",
        "tax_display",
        "wallet_applied_minor",
        "wallet_applied_display",
        "total_minor",
        "total_display",
        "amount_due_minor",
        "amount_due_display",
        "delivery_slot_id",
        "delivery_slot_label",
        "delivery_slot_date",
        "delivery_slot_window",
        "cancellation_reason",
        "created_at",
        "updated_at",
    ),
)


def _iter_order_rows(
    db: Session,
    *,
    start_dt: datetime | None = None,
    end_dt_exclusive: datetime | None = None,
    status: str | None = None,
    payment_status: str | None = None,
) -> Iterator[list[object]]:
    stmt: Select[tuple[Order]] = select(Order).order_by(Order.created_at.desc(), Order.id.asc())
    if start_dt is not None:
        stmt = stmt.where(Order.created_at >= start_dt)
    if end_dt_exclusive is not None:
        stmt = stmt.where(Order.created_at < end_dt_exclusive)
    if status is not None and status.strip():
        stmt = stmt.where(Order.status == status.strip())
    if payment_status is not None and payment_status.strip():
        stmt = stmt.where(Order.payment_status == payment_status.strip())

    for order in db.scalars(stmt.execution_options(yield_per=STREAM_CHUNK_SIZE)):
        snap = order.slot_snapshot if isinstance(order.slot_snapshot, dict) else {}
        start_t = snap.get("start_time") or ""
        end_t = snap.get("end_time") or ""
        slot_window = f"{start_t}-{end_t}" if (start_t and end_t) else ""
        yield [
            str(order.id),
            order.order_number,
            str(order.user_id),
            order.status,
            order.payment_status,
            order.payment_method,
            order.currency,
            order.subtotal_minor,
            _format_minor_display(order.subtotal_minor),
            order.discount_minor,
            _format_minor_display(order.discount_minor),
            order.delivery_fee_minor,
            _format_minor_display(order.delivery_fee_minor),
            order.tax_minor,
            _format_minor_display(order.tax_minor),
            order.wallet_applied_minor,
            _format_minor_display(order.wallet_applied_minor),
            order.total_minor,
            _format_minor_display(order.total_minor),
            order.amount_due_minor,
            _format_minor_display(order.amount_due_minor),
            str(order.slot_id) if order.slot_id else "",
            str(snap.get("label") or ""),
            str(snap.get("slot_date") or ""),
            slot_window,
            order.cancellation_reason or "",
            _format_iso_ts(order.created_at),
            _format_iso_ts(order.updated_at),
        ]


# ---------------------------------------------------------------------------
# 5. Delivery slots
# ---------------------------------------------------------------------------

DELIVERY_SLOTS_SPEC = ExportSpec(
    export_type="delivery_slots",
    filename="delivery-slots.csv",
    headers=(
        "slot_id",
        "slot_date",
        "label",
        "start_time",
        "end_time",
        "cutoff_time",
        "capacity",
        "reserved_count",
        "remaining_capacity",
        "is_active",
        "notes",
        "created_at",
        "updated_at",
    ),
)


def _iter_delivery_slot_rows(
    db: Session,
    *,
    slot_date: date | None = None,
    is_active: bool | None = None,
) -> Iterator[list[object]]:
    stmt: Select[tuple[DeliverySlot]] = select(DeliverySlot).order_by(
        DeliverySlot.slot_date.desc(),
        DeliverySlot.start_time.asc(),
        DeliverySlot.id.asc(),
    )
    if slot_date is not None:
        stmt = stmt.where(DeliverySlot.slot_date == slot_date)
    if is_active is not None:
        stmt = stmt.where(DeliverySlot.is_active == is_active)

    for slot in db.scalars(stmt.execution_options(yield_per=STREAM_CHUNK_SIZE)):
        yield [
            str(slot.id),
            slot.slot_date.isoformat(),
            slot.label,
            slot.start_time.isoformat(timespec="minutes"),
            slot.end_time.isoformat(timespec="minutes"),
            slot.cutoff_time.isoformat(timespec="minutes"),
            slot.capacity,
            slot.reserved_count,
            slot.remaining_capacity,
            str(slot.is_active).lower(),
            slot.notes or "",
            _format_iso_ts(slot.created_at),
            _format_iso_ts(slot.updated_at),
        ]


# ---------------------------------------------------------------------------
# 6. Serviceability PINs
# ---------------------------------------------------------------------------

SERVICEABILITY_SPEC = ExportSpec(
    export_type="serviceability",
    filename="serviceability.csv",
    headers=(
        "pincode_id",
        "pincode",
        "city",
        "state",
        "is_active",
        "min_order_minor",
        "currency",
        "min_order_display",
        "delivery_fee_minor",
        "delivery_fee_display",
        "notes",
        "created_at",
        "updated_at",
    ),
)


def _iter_serviceability_rows(
    db: Session,
    *,
    pincode: str | None = None,
    is_active: bool | None = None,
) -> Iterator[list[object]]:
    stmt: Select[tuple[ServiceablePincode]] = select(ServiceablePincode).order_by(
        ServiceablePincode.pincode.asc(),
        ServiceablePincode.id.asc(),
    )
    if pincode is not None and pincode.strip():
        stmt = stmt.where(ServiceablePincode.pincode.ilike(f"%{pincode.strip()}%"))
    if is_active is not None:
        stmt = stmt.where(ServiceablePincode.is_active == is_active)

    for pin in db.scalars(stmt.execution_options(yield_per=STREAM_CHUNK_SIZE)):
        yield [
            str(pin.id),
            pin.pincode,
            pin.city,
            pin.state,
            str(pin.is_active).lower(),
            pin.min_order_minor,
            "INR",
            _format_minor_display(pin.min_order_minor),
            pin.delivery_fee_minor,
            _format_minor_display(pin.delivery_fee_minor),
            pin.notes or "",
            _format_iso_ts(pin.created_at),
            _format_iso_ts(pin.updated_at),
        ]


# ---------------------------------------------------------------------------
# 7. Notifications (scoped to requesting admin)
# ---------------------------------------------------------------------------

NOTIFICATIONS_SPEC = ExportSpec(
    export_type="notifications",
    filename="notifications.csv",
    headers=(
        "notification_id",
        "user_id",
        "channel",
        "title",
        "body",
        "is_read",
        "read_at",
        "created_at",
    ),
)


def _iter_notification_rows(
    db: Session,
    *,
    admin_user_id: uuid.UUID,
    is_read: bool | None = None,
    channel: str | None = None,
) -> Iterator[list[object]]:
    stmt: Select[tuple[Notification]] = (
        select(Notification)
        .where(Notification.user_id == admin_user_id)
        .order_by(Notification.created_at.desc(), Notification.id.asc())
    )
    if is_read is not None:
        stmt = stmt.where(Notification.is_read == is_read)
    if channel is not None and channel.strip():
        stmt = stmt.where(Notification.channel == channel.strip())

    for notif in db.scalars(stmt.execution_options(yield_per=STREAM_CHUNK_SIZE)):
        yield [
            str(notif.id),
            str(notif.user_id),
            notif.channel,
            notif.title,
            notif.body,
            str(notif.is_read).lower(),
            _format_iso_ts(notif.read_at),
            _format_iso_ts(notif.created_at),
        ]


# ---------------------------------------------------------------------------
# 8. Audit events (consistent payload redaction)
# ---------------------------------------------------------------------------

AUDIT_EVENTS_SPEC = ExportSpec(
    export_type="audit_events",
    filename="audit-events.csv",
    headers=(
        "event_id",
        "actor_user_id",
        "action",
        "entity_type",
        "entity_id",
        "payload_json",
        "created_at",
    ),
)


def _iter_audit_event_rows(
    db: Session,
    *,
    action: str | None = None,
    entity_type: str | None = None,
    start_dt: datetime | None = None,
    end_dt_exclusive: datetime | None = None,
) -> Iterator[list[object]]:
    stmt: Select[tuple[AuditEvent]] = select(AuditEvent).order_by(
        AuditEvent.created_at.desc(),
        AuditEvent.id.asc(),
    )
    if action is not None and action.strip():
        stmt = stmt.where(AuditEvent.action == action.strip())
    if entity_type is not None and entity_type.strip():
        stmt = stmt.where(AuditEvent.entity_type == entity_type.strip())
    if start_dt is not None:
        stmt = stmt.where(AuditEvent.created_at >= start_dt)
    if end_dt_exclusive is not None:
        stmt = stmt.where(AuditEvent.created_at < end_dt_exclusive)

    for ev in db.scalars(stmt.execution_options(yield_per=STREAM_CHUNK_SIZE)):
        sanitized_payload = sanitize_audit_payload(
            ev.payload if isinstance(ev.payload, dict) else {}
        )
        yield [
            str(ev.id),
            str(ev.actor_user_id) if ev.actor_user_id else "",
            ev.action,
            ev.entity_type,
            ev.entity_id or "",
            json.dumps(sanitized_payload, ensure_ascii=False, separators=(",", ":")),
            _format_iso_ts(ev.created_at),
        ]


# ---------------------------------------------------------------------------
# Public streaming functions
# ---------------------------------------------------------------------------

def export_products_csv(
    db: Session,
    *,
    admin_user_id: uuid.UUID,
    category_id: str | None = None,
    status: str | None = None,
    q: str | None = None,
) -> Iterator[bytes]:
    parsed_cat = _parse_optional_uuid(category_id, field="category_id")
    return _stream_csv(
        db,
        spec=PRODUCTS_SPEC,
        admin_user_id=admin_user_id,
        filters={"category_id": category_id, "status": status, "q": q},
        row_iter_factory=lambda: _iter_product_rows(
            db, category_id=parsed_cat, status=status, q=q
        ),
    )


def export_inventory_csv(
    db: Session,
    *,
    admin_user_id: uuid.UUID,
    product_id: str | None = None,
    category_id: str | None = None,
    low_stock_only: bool = False,
    q: str | None = None,
) -> Iterator[bytes]:
    parsed_prod = _parse_optional_uuid(product_id, field="product_id")
    parsed_cat = _parse_optional_uuid(category_id, field="category_id")
    return _stream_csv(
        db,
        spec=INVENTORY_SPEC,
        admin_user_id=admin_user_id,
        filters={
            "product_id": product_id,
            "category_id": category_id,
            "low_stock_only": low_stock_only,
            "q": q,
        },
        row_iter_factory=lambda: _iter_inventory_rows(
            db,
            product_id=parsed_prod,
            category_id=parsed_cat,
            low_stock_only=low_stock_only,
            q=q,
        ),
    )


def export_customers_csv(
    db: Session,
    *,
    admin_user_id: uuid.UUID,
    q: str | None = None,
    status: str | None = None,
) -> Iterator[bytes]:
    return _stream_csv(
        db,
        spec=CUSTOMERS_SPEC,
        admin_user_id=admin_user_id,
        filters={"q": q, "status": status},
        row_iter_factory=lambda: _iter_customer_rows(db, q=q, status=status),
    )


def export_orders_csv(
    db: Session,
    *,
    admin_user_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
    all_time: bool = False,
    status: str | None = None,
    payment_status: str | None = None,
) -> Iterator[bytes]:
    # Validate date range eagerly before StreamingResponse starts.
    effective_all_time = all_time or (start_date is None and end_date is None)
    start_dt, end_dt_exclusive, _, _ = resolve_ist_date_range(
        start_date=start_date,
        end_date=end_date,
        all_time=effective_all_time,
    )
    return _stream_csv(
        db,
        spec=ORDERS_SPEC,
        admin_user_id=admin_user_id,
        filters={
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
            "all_time": all_time,
            "status": status,
            "payment_status": payment_status,
        },
        row_iter_factory=lambda: _iter_order_rows(
            db,
            start_dt=start_dt,
            end_dt_exclusive=end_dt_exclusive,
            status=status,
            payment_status=payment_status,
        ),
    )


def export_delivery_slots_csv(
    db: Session,
    *,
    admin_user_id: uuid.UUID,
    slot_date: date | None = None,
    is_active: bool | None = None,
) -> Iterator[bytes]:
    return _stream_csv(
        db,
        spec=DELIVERY_SLOTS_SPEC,
        admin_user_id=admin_user_id,
        filters={
            "slot_date": slot_date.isoformat() if slot_date else None,
            "is_active": is_active,
        },
        row_iter_factory=lambda: _iter_delivery_slot_rows(
            db, slot_date=slot_date, is_active=is_active
        ),
    )


def export_serviceability_csv(
    db: Session,
    *,
    admin_user_id: uuid.UUID,
    pincode: str | None = None,
    is_active: bool | None = None,
) -> Iterator[bytes]:
    return _stream_csv(
        db,
        spec=SERVICEABILITY_SPEC,
        admin_user_id=admin_user_id,
        filters={"pincode": pincode, "is_active": is_active},
        row_iter_factory=lambda: _iter_serviceability_rows(
            db, pincode=pincode, is_active=is_active
        ),
    )


def export_notifications_csv(
    db: Session,
    *,
    admin_user_id: uuid.UUID,
    is_read: bool | None = None,
    channel: str | None = None,
) -> Iterator[bytes]:
    return _stream_csv(
        db,
        spec=NOTIFICATIONS_SPEC,
        admin_user_id=admin_user_id,
        filters={"is_read": is_read, "channel": channel},
        row_iter_factory=lambda: _iter_notification_rows(
            db, admin_user_id=admin_user_id, is_read=is_read, channel=channel
        ),
    )


def export_audit_events_csv(
    db: Session,
    *,
    admin_user_id: uuid.UUID,
    action: str | None = None,
    entity_type: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> Iterator[bytes]:
    # Validate date range eagerly before StreamingResponse starts.
    effective_all_time = start_date is None and end_date is None
    start_dt, end_dt_exclusive, _, _ = resolve_ist_date_range(
        start_date=start_date,
        end_date=end_date,
        all_time=effective_all_time,
    )
    return _stream_csv(
        db,
        spec=AUDIT_EVENTS_SPEC,
        admin_user_id=admin_user_id,
        filters={
            "action": action,
            "entity_type": entity_type,
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
        },
        row_iter_factory=lambda: _iter_audit_event_rows(
            db,
            action=action,
            entity_type=entity_type,
            start_dt=start_dt,
            end_dt_exclusive=end_dt_exclusive,
        ),
    )


def export_all_zip(
    db: Session,
    *,
    admin_user_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
    all_time: bool = False,
) -> bytes:
    """Generate an in-memory ZIP archive containing all 8 CSV exports and record audit."""
    effective_all_time = all_time or (start_date is None and end_date is None)
    start_dt, end_dt_exclusive, _, _ = resolve_ist_date_range(
        start_date=start_date,
        end_date=end_date,
        all_time=effective_all_time,
    )
    datasets: list[tuple[ExportSpec, Iterator[list[object]]]] = [
        (PRODUCTS_SPEC, _iter_product_rows(db)),
        (INVENTORY_SPEC, _iter_inventory_rows(db)),
        (CUSTOMERS_SPEC, _iter_customer_rows(db)),
        (
            ORDERS_SPEC,
            _iter_order_rows(db, start_dt=start_dt, end_dt_exclusive=end_dt_exclusive),
        ),
        (DELIVERY_SLOTS_SPEC, _iter_delivery_slot_rows(db)),
        (SERVICEABILITY_SPEC, _iter_serviceability_rows(db)),
        (NOTIFICATIONS_SPEC, _iter_notification_rows(db, admin_user_id=admin_user_id)),
        (
            AUDIT_EVENTS_SPEC,
            _iter_audit_event_rows(db, start_dt=start_dt, end_dt_exclusive=end_dt_exclusive),
        ),
    ]

    zip_buf = io.BytesIO()
    file_counts: dict[str, int] = {}
    total_rows = 0

    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for spec, rows in datasets:
            csv_bytes, count = _collect_csv_bytes(spec, rows)
            zf.writestr(spec.filename, csv_bytes)
            file_counts[spec.export_type] = count
            total_rows += count

    _record_export_audit(
        db,
        admin_user_id=admin_user_id,
        export_type="all_zip",
        filters={
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
            "all_time": all_time,
        },
        row_count=total_rows,
        extra={"file_counts": file_counts},
    )
    return zip_buf.getvalue()


__all__ = [
    "export_all_zip",
    "export_audit_events_csv",
    "export_customers_csv",
    "export_delivery_slots_csv",
    "export_inventory_csv",
    "export_notifications_csv",
    "export_orders_csv",
    "export_products_csv",
    "export_serviceability_csv",
]
