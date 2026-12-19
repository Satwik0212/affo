"""Database repository for persistent customer shopping carts."""

import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, selectinload

from app.models.cart import Cart, CartItem
from app.models.inventory import InventoryBalance
from app.models.product import Product
from app.models.product_variant import ProductVariant


def get_cart_with_items(
    session: Session,
    user_id: uuid.UUID,
    *,
    for_update: bool = False,
) -> Cart | None:
    """Fetch a user's cart with items, variant pricing, product, category, and media."""
    stmt = (
        select(Cart)
        .where(Cart.user_id == user_id)
        .options(
            selectinload(Cart.items)
            .selectinload(CartItem.variant)
            .selectinload(ProductVariant.product)
            .selectinload(Product.category),
            selectinload(Cart.items)
            .selectinload(CartItem.variant)
            .selectinload(ProductVariant.product)
            .selectinload(Product.media),
        )
    )
    if for_update:
        stmt = stmt.with_for_update()
    stmt = stmt.execution_options(populate_existing=True)
    return session.scalar(stmt)


def get_inventory_balances_for_variants(
    session: Session,
    variant_ids: list[uuid.UUID],
) -> dict[uuid.UUID, InventoryBalance]:
    """Fetch inventory balances for a list of variant IDs."""
    if not variant_ids or not hasattr(session, "scalars"):
        return {}
    stmt = select(InventoryBalance).where(InventoryBalance.variant_id.in_(variant_ids))
    return {b.variant_id: b for b in session.scalars(stmt)}


def get_or_create_cart(session: Session, user_id: uuid.UUID) -> Cart:
    """Return the user's cart, creating and locking it safely under concurrent requests."""
    cart = get_cart_with_items(session, user_id, for_update=True)
    if cart is not None:
        return cart
    stmt = (
        pg_insert(Cart)
        .values(user_id=user_id)
        .on_conflict_do_nothing(index_elements=[Cart.user_id])
    )
    session.execute(stmt)
    session.flush()
    created = get_cart_with_items(session, user_id, for_update=True)
    assert created is not None
    return created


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
