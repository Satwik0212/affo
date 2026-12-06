"""Database repository for persistent customer shopping carts."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cart import Cart, CartItem
from app.models.product import Product
from app.models.product_variant import ProductVariant


async def get_cart_with_items(session: AsyncSession, user_id: uuid.UUID) -> Cart | None:
    """Fetch a user's cart with items and variant pricing."""
    stmt = (
        select(Cart)
        .where(Cart.user_id == user_id)
        .options(selectinload(Cart.items).selectinload(CartItem.variant))
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_or_create_cart(session: AsyncSession, user_id: uuid.UUID) -> Cart:
    """Return the user's cart, creating one if it does not exist."""
    cart = await get_cart_with_items(session, user_id)
    if cart is not None:
        return cart
    cart = Cart(user_id=user_id)
    session.add(cart)
    await session.flush()
    return cart


async def get_active_variant(
    session: AsyncSession,
    variant_id: uuid.UUID,
) -> ProductVariant | None:
    """Fetch an active variant belonging to an active product and category."""
    stmt = (
        select(ProductVariant)
        .join(Product, ProductVariant.product_id == Product.id)
        .where(
            ProductVariant.id == variant_id,
            ProductVariant.is_active.is_(True),
            Product.status == "active",
        )
        .options(selectinload(ProductVariant.product).selectinload(Product.category))
    )
    variant = (await session.execute(stmt)).scalar_one_or_none()
    if variant is None or not variant.product.category.is_active:
        return None
    return variant


async def upsert_cart_item(
    session: AsyncSession,
    cart_id: uuid.UUID,
    variant_id: uuid.UUID,
    quantity: int,
) -> None:
    """Idempotently set the quantity for a variant in the cart."""
    stmt = select(CartItem).where(
        CartItem.cart_id == cart_id,
        CartItem.variant_id == variant_id,
    )
    item = (await session.execute(stmt)).scalar_one_or_none()
    if item is None:
        session.add(CartItem(cart_id=cart_id, variant_id=variant_id, quantity=quantity))
    else:
        item.quantity = quantity
    await session.flush()


async def delete_cart_item(
    session: AsyncSession,
    cart_id: uuid.UUID,
    variant_id: uuid.UUID,
) -> None:
    """Remove a variant line from the cart if present."""
    stmt = select(CartItem).where(
        CartItem.cart_id == cart_id,
        CartItem.variant_id == variant_id,
    )
    item = (await session.execute(stmt)).scalar_one_or_none()
    if item is not None:
        await session.delete(item)
        await session.flush()
