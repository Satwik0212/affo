"""Shopping cart service layer."""

import uuid

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, ValidationDomainError
from app.models.cart import Cart, CartItem
from app.models.inventory import InventoryBalance
from app.models.user import User
from app.repositories import carts as carts_repo
from app.schemas.cart import CartLine, CartResponse
from app.schemas.common import Money


def _evaluate_line_availability(
    item: CartItem,
    balances: dict[uuid.UUID, InventoryBalance],
) -> tuple[bool, str | None]:
    variant = item.variant
    if variant is None or not variant.is_active:
        return False, "Variant is no longer available."
    product = getattr(variant, "product", None)
    if product is None or product.status != "active":
        return False, "Product is no longer active."
    category = getattr(product, "category", None)
    if category is None or not category.is_active:
        return False, "Category is no longer active."
    bal = balances.get(item.variant_id)
    if bal is None:
        return False, "Out of stock."
    available_qty = bal.on_hand - bal.reserved
    if available_qty <= 0:
        return False, "Out of stock."
    if available_qty < item.quantity:
        return False, f"Only {available_qty} units available."
    return True, None


def _primary_image_url(item: CartItem) -> str | None:
    variant = item.variant
    product = getattr(variant, "product", None) if variant is not None else None
    media = getattr(product, "media", None) if product is not None else None
    if not media:
        return None
    images = [m for m in media if m.media_type == "image"]
    if not images:
        return None
    images.sort(key=lambda m: (not m.is_primary, m.sort_order, m.id))
    return images[0].url


def _to_cart_response(
    cart: Cart | None,
    balances: dict[uuid.UUID, InventoryBalance] | None = None,
) -> CartResponse:
    if cart is None:
        return CartResponse(items=[])
    bal_map = balances or {}
    sorted_items = sorted(
        cart.items,
        key=lambda i: (
            getattr(i, "created_at", None) is None,
            str(getattr(i, "created_at", "") or ""),
            str(getattr(i, "id", i.variant_id)),
        ),
    )
    lines: list[CartLine] = []
    for item in sorted_items:
        variant = item.variant
        product = getattr(variant, "product", None) if variant is not None else None
        available, reason = _evaluate_line_availability(item, bal_map)
        lines.append(
            CartLine(
                variant_id=str(item.variant_id),
                quantity=item.quantity,
                display_price=Money(
                    amount_minor=variant.price_minor,
                    currency=variant.currency,
                )
                if variant is not None
                else None,
                product_id=str(product.id) if product is not None else None,
                product_name=product.name if product is not None else None,
                product_slug=product.slug if product is not None else None,
                variant_label=variant.label if variant is not None else None,
                unit=variant.unit if variant is not None else None,
                image_url=_primary_image_url(item),
                available=available,
                unavailable_reason=reason,
            )
        )
    return CartResponse(items=lines)


def get_cart(session: Session, user: User) -> CartResponse:
    """Return the authenticated user's cart with metadata and live availability."""
    cart = carts_repo.get_cart_with_items(session, user.id)
    if cart is None:
        return CartResponse(items=[])
    balances = carts_repo.get_inventory_balances_for_variants(
        session, [item.variant_id for item in cart.items]
    )
    return _to_cart_response(cart, balances)


def upsert_cart_item(
    session: Session,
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
    if quantity > 99:
        raise ValidationDomainError(
            "Quantity must not exceed 99.",
            fields=[{"field": "quantity", "message": "Must not exceed 99."}],
        )

    try:
        parsed_variant_id = uuid.UUID(variant_id)
    except ValueError as exc:
        raise NotFoundError(f"Product variant {variant_id} not found") from exc

    variant = carts_repo.get_active_variant(session, parsed_variant_id)
    if variant is None:
        raise NotFoundError(f"Product variant {variant_id} not found")

    cart = carts_repo.get_or_create_cart(session, user.id)
    existing_variant_ids = {item.variant_id for item in cart.items}
    if parsed_variant_id not in existing_variant_ids and len(existing_variant_ids) >= 50:
        raise ValidationDomainError(
            "Cart cannot exceed 50 distinct items.",
            fields=[{"field": "variant_id", "message": "Maximum 50 distinct items allowed."}],
        )
    carts_repo.upsert_cart_item(session, cart.id, parsed_variant_id, quantity)
    session.commit()

    refreshed = carts_repo.get_cart_with_items(session, user.id)
    balances = (
        carts_repo.get_inventory_balances_for_variants(
            session, [item.variant_id for item in refreshed.items]
        )
        if refreshed is not None
        else {}
    )
    return _to_cart_response(refreshed, balances)


def remove_cart_item(
    session: Session,
    user: User,
    variant_id: str,
) -> None:
    """Idempotently remove a variant line from the user's cart."""
    try:
        parsed_variant_id = uuid.UUID(variant_id)
    except ValueError:
        return

    cart = carts_repo.get_cart_with_items(session, user.id)
    if cart is None:
        return

    carts_repo.delete_cart_item(session, cart.id, parsed_variant_id)
    session.commit()
