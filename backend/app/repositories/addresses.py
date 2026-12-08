"""Database repository for user-scoped saved delivery addresses."""

import uuid

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models.address import Address
from app.models.checkout_quote import CheckoutQuote
from app.models.user import User


def lock_user_for_addresses(session: Session, user_id: uuid.UUID) -> None:
    """Serialize address mutations for a user via a row lock on users."""
    session.execute(select(User.id).where(User.id == user_id).with_for_update())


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
    """Delete an address row (clearing referencing checkout quotes) and flush."""
    session.execute(delete(CheckoutQuote).where(CheckoutQuote.address_id == address.id))
    session.delete(address)
    session.flush()


def get_next_fallback_default_address(
    session: Session,
    user_id: uuid.UUID,
) -> Address | None:
    """Return the deterministic fallback address to promote after deleting default."""
    stmt = (
        select(Address)
        .where(Address.user_id == user_id)
        .order_by(Address.created_at.asc(), Address.id.asc())
        .limit(1)
    )
    return session.scalar(stmt)
