"""Database repository for customer order queries."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.order import Order
from app.repositories.catalogue import decode_offset_cursor, encode_offset_cursor


async def list_user_orders(
    session: AsyncSession,
    user_id: uuid.UUID,
    *,
    cursor: str | None = None,
    limit: int = 20,
) -> tuple[list[Order], str | None]:
    """List orders for a user in reverse chronological order with cursor pagination."""
    offset = decode_offset_cursor(cursor)
    stmt = (
        select(Order)
        .where(Order.user_id == user_id)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .offset(offset)
        .limit(limit + 1)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        next_cursor = encode_offset_cursor(offset + limit)
    return rows, next_cursor


async def get_user_order_by_id(
    session: AsyncSession,
    user_id: uuid.UUID,
    order_id: uuid.UUID,
) -> Order | None:
    """Fetch a single order with items, strictly scoped to its owner."""
    stmt = (
        select(Order)
        .where(Order.id == order_id, Order.user_id == user_id)
        .options(selectinload(Order.items))
    )
    return (await session.execute(stmt)).scalar_one_or_none()
