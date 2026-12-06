"""Database repository for user-scoped saved delivery addresses."""

import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.address import Address


async def list_user_addresses(session: AsyncSession, user_id: uuid.UUID) -> list[Address]:
    """Return all saved addresses for a user, default first."""
    stmt = (
        select(Address)
        .where(Address.user_id == user_id)
        .order_by(Address.is_default.desc(), Address.created_at.asc(), Address.id.asc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_user_address(
    session: AsyncSession,
    user_id: uuid.UUID,
    address_id: uuid.UUID,
) -> Address | None:
    """Return an address only if it belongs to the given user."""
    stmt = select(Address).where(Address.id == address_id, Address.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def clear_default_addresses(
    session: AsyncSession,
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
    await session.execute(stmt)


async def add_address(session: AsyncSession, address: Address) -> Address:
    """Persist a new address row and flush."""
    session.add(address)
    await session.flush()
    await session.refresh(address)
    return address


async def delete_address(session: AsyncSession, address: Address) -> None:
    """Delete an address row and flush."""
    await session.delete(address)
    await session.flush()
