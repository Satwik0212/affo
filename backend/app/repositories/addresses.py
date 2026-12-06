"""Database repository for user-scoped saved delivery addresses."""

import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.address import Address


def list_user_addresses(session: Session, user_id: uuid.UUID) -> list[Address]:
    """Return all saved addresses for a user, default first."""
    stmt = (
        select(Address)
        .where(Address.user_id == user_id)
        .order_by(Address.is_default.desc(), Address.created_at.asc(), Address.id.asc())
    )
    return list(session.scalars(stmt).all())


def get_user_address(
    session: Session,
    user_id: uuid.UUID,
    address_id: uuid.UUID,
) -> Address | None:
    """Return an address only if it belongs to the given user."""
    stmt = select(Address).where(Address.id == address_id, Address.user_id == user_id)
    return session.scalar(stmt)


def clear_default_addresses(
    session: Session,
    user_id: uuid.UUID,
    *,
    exclude_id: uuid.UUID | None = None,
) -> None:
    """Unset is_default on existing addresses for a user."""
    stmt = (
        update(Address)
        .where(Address.user_id == user_id, Address.is_default.is_(True))
        .values(is_default=False)
    )
    if exclude_id is not None:
        stmt = stmt.where(Address.id != exclude_id)
    session.execute(stmt)


def add_address(session: Session, address: Address) -> Address:
    """Persist a new address row and flush."""
    session.add(address)
    session.flush()
    session.refresh(address)
    return address


def delete_address(session: Session, address: Address) -> None:
    """Delete an address row and flush."""
    session.delete(address)
    session.flush()
