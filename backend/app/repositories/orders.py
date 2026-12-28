"""Database repository for customer and admin order queries."""

import base64
import binascii
import json
import uuid
from datetime import datetime

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ValidationDomainError
from app.models.order import Order
from app.repositories.catalogue import decode_offset_cursor, encode_offset_cursor


def _encode_order_keyset_cursor(order: Order) -> str:
    payload = {"created_at": order.created_at.isoformat(), "id": str(order.id)}
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _decode_order_keyset_cursor(cursor: str | None) -> tuple[datetime, uuid.UUID] | None:
    if cursor is None or not cursor.strip():
        return None
    try:
        decoded = base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8")
        data = json.loads(decoded)
        created_at = datetime.fromisoformat(data["created_at"])
        order_id = uuid.UUID(data["id"])
        return created_at, order_id
    except (
        binascii.Error,
        UnicodeDecodeError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
    ) as exc:
        raise ValidationDomainError(
            "Invalid pagination cursor.",
            fields=[{"field": "cursor", "message": "Invalid cursor."}],
        ) from exc


def list_user_orders(
    session: Session,
    user_id: uuid.UUID,
    *,
    cursor: str | None = None,
    limit: int = 20,
) -> tuple[list[Order], str | None]:
    """List orders for a user in reverse chronological order with keyset pagination."""
    keyset = _decode_order_keyset_cursor(cursor)
    stmt = select(Order).where(Order.user_id == user_id)
    if keyset is not None:
        cursor_created_at, cursor_id = keyset
        stmt = stmt.where(tuple_(Order.created_at, Order.id) < (cursor_created_at, cursor_id))
    stmt = stmt.order_by(Order.created_at.desc(), Order.id.desc()).limit(limit + 1)
    rows = list(session.scalars(stmt).all())
    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        next_cursor = _encode_order_keyset_cursor(rows[-1])
    return rows, next_cursor


def get_user_order_by_id(
    session: Session,
    user_id: uuid.UUID,
    order_id: uuid.UUID,
) -> Order | None:
    """Fetch a single order with items, strictly scoped to its owner."""
    stmt = (
        select(Order)
        .where(Order.id == order_id, Order.user_id == user_id)
        .options(
            selectinload(Order.items),
            selectinload(Order.status_events),
            selectinload(Order.payment_attempts),
        )
    )
    return session.scalar(stmt)


def list_admin_orders(
    session: Session,
    *,
    status: str | None = None,
    cursor: str | None = None,
    limit: int = 20,
) -> tuple[list[Order], str | None]:
    """List all orders for admin review with optional status filter and pagination."""
    offset = decode_offset_cursor(cursor)
    stmt = select(Order)
    if status and status != "all":
        stmt = stmt.where(Order.status == status)
    stmt = stmt.order_by(Order.created_at.desc(), Order.id.desc()).offset(offset).limit(limit + 1)
    rows = list(session.scalars(stmt).all())
    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        next_cursor = encode_offset_cursor(offset + limit)
    return rows, next_cursor


def get_admin_order_by_id(
    session: Session,
    order_id: uuid.UUID,
) -> Order | None:
    """Fetch any order with items, status events, and payment attempts for admin inspection."""
    stmt = (
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items),
            selectinload(Order.status_events),
            selectinload(Order.payment_attempts),
        )
    )
    return session.scalar(stmt)
