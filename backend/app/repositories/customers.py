"""Admin customer directory repository."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.catalogue import decode_offset_cursor, encode_offset_cursor


def list_customers(
    session: Session,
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
    rows = list(session.scalars(stmt).all())
    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        next_cursor = encode_offset_cursor(offset + limit)
    return rows, next_cursor
