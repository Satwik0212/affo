"""Database repository for persistent customer shopping carts."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.cart import Cart, CartItem
from app.models.product import Product
from app.models.product_variant import ProductVariant


def get_cart_with_items(session: Session, user_id: uuid.UUID) -> Cart | None:
    """Fetch a user's cart with items and variant pricing."""
    stmt = (
        select(Cart)
        .where(Cart.user_id == user_id)
        .options(selectinload(Cart.items).selectinload(CartItem.variant))
    )
    return session.scalar(stmt)


def get_or_create_cart(session: Session, user_id: uuid.UUID) -> Cart:
    """Return the user's cart, creating one if it does not exist."""
    cart = get_cart_with_items(session, user_id)
    if cart is not None:
        return cart
    cart = Cart(user_id=user_id)
    session.add(cart)
    session.flush()
    return cart


def get_active_variant(
    session: Session,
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
    variant = session.scalar(stmt)
    if variant is None or not variant.product.category.is_active:
        return None
    return variant


def upsert_cart_item(
    session: Session,
    cart_id: uuid.UUID,
    variant_id: uuid.UUID,
    quantity: int,
) -> None:
    """Idempotently set the quantity for a variant in the cart."""
    stmt = select(CartItem).where(
        CartItem.cart_id == cart_id,
        CartItem.variant_id == variant_id,
    )
    item = session.scalar(stmt)
    if item is None:
        session.add(CartItem(cart_id=cart_id, variant_id=variant_id, quantity=quantity))
    else:
        item.quantity = quantity
    session.flush()


def delete_cart_item(
    session: Session,
    cart_id: uuid.UUID,
    variant_id: uuid.UUID,
) -> None:
    """Remove a variant line from the cart if present."""
    stmt = select(CartItem).where(
        CartItem.cart_id == cart_id,
        CartItem.variant_id == variant_id,
    )
    item = session.scalar(stmt)
    if item is not None:
        session.delete(item)
        session.flush()
