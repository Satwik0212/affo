"""Shopping cart service layer."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError, ValidationDomainError
from app.models.cart import Cart
from app.models.user import User
from app.repositories import carts as carts_repo
from app.schemas.cart import CartLine, CartResponse
from app.schemas.common import Money


def _to_cart_response(cart: Cart | None) -> CartResponse:
    if cart is None:
        return CartResponse(items=[])
    return CartResponse(
        items=[
            CartLine(
                variant_id=str(item.variant_id),
                quantity=item.quantity,
                display_price=Money(
                    amount_minor=item.variant.price_minor,
                    currency=item.variant.currency,
                )
                if item.variant is not None
                else None,
            )
            for item in cart.items
        ]
    )


async def get_cart(session: AsyncSession, user: User) -> CartResponse:
    """Return the authenticated user's cart."""
    cart = await carts_repo.get_cart_with_items(session, user.id)
    return _to_cart_response(cart)


async def upsert_cart_item(
    session: AsyncSession,
    user: User,
    variant_id: str,
    quantity: int,
) -> CartResponse:
    """Idempotently set a variant's quantity in the user's cart."""
    if quantity <= 0:
        raise ValidationDomainError(
            "Quantity must be at least 1.",
            fields=[{"field": "quantity", "message": "Must be at least 1."}],
        )

    try:
        parsed_variant_id = uuid.UUID(variant_id)
    except ValueError as exc:
        raise NotFoundError(f"Product variant {variant_id} not found") from exc

    variant = await carts_repo.get_active_variant(session, parsed_variant_id)
    if variant is None:
        raise NotFoundError(f"Product variant {variant_id} not found")

    cart = await carts_repo.get_or_create_cart(session, user.id)
    await carts_repo.upsert_cart_item(session, cart.id, parsed_variant_id, quantity)
    await session.commit()

    refreshed = await carts_repo.get_cart_with_items(session, user.id)
    return _to_cart_response(refreshed)


async def remove_cart_item(
    session: AsyncSession,
    user: User,
    variant_id: str,
) -> None:
    """Idempotently remove a variant line from the user's cart."""
    try:
        parsed_variant_id = uuid.UUID(variant_id)
    except ValueError:
        return

    cart = await carts_repo.get_cart_with_items(session, user.id)
    if cart is None:
        return

    await carts_repo.delete_cart_item(session, cart.id, parsed_variant_id)
    await session.commit()
