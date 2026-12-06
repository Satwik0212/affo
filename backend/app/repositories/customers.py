"""Admin customer directory repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.catalogue import decode_offset_cursor, encode_offset_cursor


async def list_customers(
    session: AsyncSession,
    *,
    cursor: str | None = None,
    limit: int = 50,
) -> tuple[list[User], str | None]:
    """List customer accounts in reverse chronological order."""
    offset = decode_offset_cursor(cursor)
    stmt = (
        select(User)
        .where(User.role == "customer")
        .order_by(User.created_at.desc(), User.id.desc())
        .offset(offset)
        .limit(limit + 1)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        next_cursor = encode_offset_cursor(offset + limit)
    return rows, next_cursor
