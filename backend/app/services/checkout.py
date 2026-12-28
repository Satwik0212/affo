"""Domain services for checkout quotes, idempotent execution, and order creation."""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.config import Settings, get_settings
from app.core.errors import (
    AuthorizationError,
    ConflictError,
    IdempotencyConflictError,
    InsufficientStockError,
    NotFoundError,
    ValidationDomainError,
)
from app.models.address import Address
from app.models.cart import Cart, CartItem
from app.models.checkout_quote import CheckoutQuote, CheckoutQuoteItem
from app.models.delivery_slot import DeliverySlot
from app.models.idempotency import IdempotencyRecord
from app.models.inventory import InventoryBalance
from app.models.inventory_movement import InventoryMovement
from app.models.inventory_reservation import InventoryReservation
from app.models.order import Order
from app.models.order_event import OrderStatusEvent
from app.models.order_item import OrderItem
from app.models.payment import PaymentAttempt
from app.models.product import Product
from app.models.product_variant import ProductVariant
from app.models.serviceability import ServiceablePincode
from app.models.store_setting import StoreSetting
from app.models.user import User
from app.repositories import delivery as delivery_repo
from app.repositories import serviceability as serviceability_repo
from app.services import delivery as delivery_service
from app.services.delivery import is_slot_open_for_booking

_IDEMPOTENCY_SCOPE_MAX_LEN = 64
_IDEMPOTENCY_KEY_MAX_LEN = 128
_REQUEST_HASH_MAX_LEN = 128
_PAYMENT_METHOD_MAX_LEN = 32
_PROVIDER_MAX_LEN = 64


@dataclass(frozen=True)
class IdempotentResult:
    """Outcome of executing or replaying an idempotent operation."""

    status_code: int
    body: dict[str, Any]
    replayed: bool


@dataclass(frozen=True)
class OrderCreationResult:
    """Outcome of creating or replaying an order from the user's cart."""

    order: Order
    replayed: bool
    response_status: int
    response_body: dict[str, Any]


def _resolve_now(now: datetime | None) -> datetime:
    if now is None:
        return datetime.now(UTC)
    if now.tzinfo is None:
        return now.replace(tzinfo=UTC)
    return now


def compute_request_hash(payload: Mapping[str, Any]) -> str:
    """Compute a deterministic SHA-256 hex digest over canonical JSON request parameters."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def execute_idempotent(
    session: Session,
    *,
    user_id: uuid.UUID,
    scope: str,
    idempotency_key: str,
    request_hash: str,
    handler: Callable[[], tuple[int, dict[str, Any]]],
    ttl: timedelta | None = None,
    now: datetime | None = None,
) -> IdempotentResult:
    """Execute handler once per active idempotency key, replaying or raising 409 on conflict."""
    clean_scope = scope.strip()
    clean_key = idempotency_key.strip()
    clean_hash = request_hash.strip()
    if not clean_scope or len(clean_scope) > _IDEMPOTENCY_SCOPE_MAX_LEN:
        raise ValidationDomainError(
            f"Idempotency scope must be between 1 and {_IDEMPOTENCY_SCOPE_MAX_LEN} characters."
        )
    if not clean_key or len(clean_key) > _IDEMPOTENCY_KEY_MAX_LEN:
        raise ValidationDomainError(
            f"Idempotency key must be between 1 and {_IDEMPOTENCY_KEY_MAX_LEN} characters."
        )
    if not clean_hash or len(clean_hash) > _REQUEST_HASH_MAX_LEN:
        raise ValidationDomainError(
            f"Request hash must be between 1 and {_REQUEST_HASH_MAX_LEN} characters."
        )

    current_now = _resolve_now(now)
    effective_ttl = ttl if ttl is not None else get_settings().idempotency_ttl

    existing_record = session.scalar(
        select(IdempotencyRecord)
        .where(
            IdempotencyRecord.user_id == user_id,
            IdempotencyRecord.scope == clean_scope,
            IdempotencyRecord.idempotency_key == clean_key,
        )
        .with_for_update()
    )

    if existing_record is not None:
        if existing_record.expires_at > current_now:
            if existing_record.request_hash == clean_hash:
                return IdempotentResult(
                    status_code=existing_record.response_status,
                    body=dict(existing_record.response_body),
                    replayed=True,
                )
            raise IdempotencyConflictError(
                "Idempotency key reused with a different request payload."
            )

        status_code, body = handler()
        existing_record.request_hash = clean_hash
        existing_record.response_status = status_code
        existing_record.response_body = body
        existing_record.expires_at = current_now + effective_ttl
        session.flush()
        return IdempotentResult(status_code=status_code, body=body, replayed=False)

    try:
        with session.begin_nested():
            status_code, body = handler()
            record = IdempotencyRecord(
                user_id=user_id,
                scope=clean_scope,
                idempotency_key=clean_key,
                request_hash=clean_hash,
                response_status=status_code,
                response_body=body,
                expires_at=current_now + effective_ttl,
                created_at=current_now,
            )
            session.add(record)
            session.flush()
        return IdempotentResult(status_code=status_code, body=body, replayed=False)
    except IntegrityError:
        concurrent_record = session.scalar(
            select(IdempotencyRecord).where(
                IdempotencyRecord.user_id == user_id,
                IdempotencyRecord.scope == clean_scope,
                IdempotencyRecord.idempotency_key == clean_key,
            )
        )
        if concurrent_record is None:
            raise
        if concurrent_record.request_hash == clean_hash:
            return IdempotentResult(
                status_code=concurrent_record.response_status,
                body=dict(concurrent_record.response_body),
                replayed=True,
            )
        raise IdempotencyConflictError(
            "Idempotency key reused with a different request payload."
        ) from None


def _validate_active_user_and_address(
    session: Session,
    *,
    user_id: uuid.UUID,
    address_id: uuid.UUID,
) -> tuple[User, Address]:
    user = session.get(User, user_id)
    if user is None:
        raise NotFoundError(f"User {user_id} was not found.")
    if user.status != "active":
        raise AuthorizationError("User account is not active.")

    address = session.get(Address, address_id)
    if address is None:
        raise NotFoundError(f"Address {address_id} was not found.")
    if address.user_id != user_id:
        raise AuthorizationError("Address does not belong to user.")

    return user, address


def _build_slot_snapshot(slot: DeliverySlot) -> dict[str, Any]:
    """Build an immutable delivery-slot snapshot dictionary."""
    return {
        "id": str(slot.id),
        "slot_date": slot.slot_date.isoformat(),
        "label": slot.label,
        "start_time": slot.start_time.isoformat(),
        "end_time": slot.end_time.isoformat(),
        "cutoff_time": slot.cutoff_time.isoformat(),
        "timezone": "Asia/Kolkata",
    }


def _validate_serviceable_pincode(
    session: Session,
    *,
    pincode: str,
) -> ServiceablePincode:
    """Validate that a PIN code exists and is active for delivery."""
    serviceable_pincode = serviceability_repo.get_by_pincode(
        session,
        pincode=pincode,
    )
    if serviceable_pincode is None or not serviceable_pincode.is_active:
        raise ValidationDomainError(
            f"Delivery is not currently available for PIN code {pincode}.",
            fields=[
                {
                    "field": "address_id",
                    "message": f"Delivery is not currently available for PIN code {pincode}.",
                }
            ],
        )
    return serviceable_pincode


def _validate_min_order_amount(
    *,
    subtotal_minor: int,
    serviceable_pincode: ServiceablePincode,
    pincode: str,
) -> None:
    """Enforce the minimum order subtotal configured for a serviceable PIN code."""
    if subtotal_minor < serviceable_pincode.min_order_minor:
        raise ValidationDomainError(
            f"Minimum order amount for PIN code {pincode} is "
            f"{serviceable_pincode.min_order_minor} minor units.",
            fields=[
                {
                    "field": "address_id",
                    "message": (
                        f"Subtotal {subtotal_minor} is below the minimum order amount "
                        f"({serviceable_pincode.min_order_minor}) for PIN code {pincode}."
                    ),
                }
            ],
        )


def _parse_optional_slot_id(slot_id: str | None) -> uuid.UUID | None:
    """Parse an optional slot_id string into a UUID, raising 422 on invalid input."""
    if slot_id is None or not slot_id.strip():
        return None
    try:
        return uuid.UUID(slot_id.strip())
    except ValueError as exc:
        raise ValidationDomainError(
            "Invalid slot_id.",
            fields=[{"field": "slot_id", "message": "Must be a valid UUID."}],
        ) from exc


def create_checkout_quote(
    session: Session,
    *,
    user_id: uuid.UUID,
    address_id: uuid.UUID,
    slot_id: str | None = None,
    coupon_code: str | None = None,
    wallet_amount_minor: int | None = None,
    now: datetime | None = None,
    settings: Settings | None = None,
) -> CheckoutQuote:
    """Create an advisory checkout quote snapshot without reserving inventory."""
    current_now = _resolve_now(now)
    effective_settings = settings or get_settings()

    unsupported_fields: list[dict[str, str]] = []
    if coupon_code is not None and coupon_code.strip():
        unsupported_fields.append(
            {"field": "coupon_code", "message": "Coupons are not yet supported."}
        )
    if wallet_amount_minor is not None and wallet_amount_minor > 0:
        unsupported_fields.append(
            {
                "field": "wallet_amount_minor",
                "message": "Wallet payments are not yet supported.",
            }
        )
    if unsupported_fields:
        raise ValidationDomainError(
            "Unsupported checkout quote fields.",
            fields=unsupported_fields,
        )

    _, address = _validate_active_user_and_address(
        session,
        user_id=user_id,
        address_id=address_id,
    )

    serviceable_pincode = _validate_serviceable_pincode(session, pincode=address.pincode)

    resolved_slot_id: uuid.UUID | None = None
    slot_snapshot: dict[str, Any] | None = None
    parsed_slot_id = _parse_optional_slot_id(slot_id)
    if parsed_slot_id is not None:
        slot = delivery_repo.get_slot_for_update(session, slot_id=parsed_slot_id)
        if slot is None:
            raise NotFoundError(f"Delivery slot {parsed_slot_id} was not found.")
        if not slot.is_active:
            raise ConflictError(
                "Delivery slot is not active.",
                fields=[{"field": "slot_id", "message": "Delivery slot is not active."}],
            )
        if slot.reserved_count >= slot.capacity:
            raise ConflictError(
                "Delivery slot is full.",
                fields=[{"field": "slot_id", "message": "Delivery slot is full."}],
            )
        if not is_slot_open_for_booking(slot, now_utc=current_now):
            raise ConflictError(
                "Delivery slot booking cutoff has passed.",
                fields=[
                    {
                        "field": "slot_id",
                        "message": "Delivery slot booking cutoff has passed.",
                    }
                ],
            )
        resolved_slot_id = slot.id
        slot_snapshot = _build_slot_snapshot(slot)

    cart = session.scalar(select(Cart).where(Cart.user_id == user_id).with_for_update())
    if cart is None:
        raise ValidationDomainError("Cart is empty.")

    cart_items = list(
        session.scalars(
            select(CartItem)
            .where(CartItem.cart_id == cart.id)
            .order_by(CartItem.variant_id.asc(), CartItem.id.asc())
        )
    )
    if not cart_items:
        raise ValidationDomainError("Cart is empty.")

    variant_ids = [item.variant_id for item in cart_items]
    variants = {
        variant.id: variant
        for variant in session.scalars(
            select(ProductVariant)
            .where(ProductVariant.id.in_(variant_ids))
            .options(joinedload(ProductVariant.product).joinedload(Product.category))
        )
    }
    balances = {
        balance.variant_id: balance
        for balance in session.scalars(
            select(InventoryBalance).where(InventoryBalance.variant_id.in_(variant_ids))
        )
    }

    issues: list[str] = []
    subtotal_minor = 0
    quote_items: list[CheckoutQuoteItem] = []

    for item in cart_items:
        variant = variants.get(item.variant_id)
        if variant is None:
            raise NotFoundError(f"Product variant {item.variant_id} was not found.")

        product = variant.product
        category = product.category

        if not variant.is_active:
            issues.append(
                f"Variant {variant.sku} ({product.name} - {variant.label}) is inactive."
            )
        elif product.status != "active":
            issues.append(f"Product {product.name} ({variant.sku}) is not active.")
        elif not category.is_active:
            issues.append(
                f"Category {category.name} for {product.name} ({variant.sku}) is inactive."
            )

        if variant.currency != "INR":
            issues.append(
                f"Variant {variant.sku} uses unsupported currency {variant.currency}."
            )

        balance = balances.get(variant.id)
        available = (balance.on_hand - balance.reserved) if balance is not None else 0
        if available < item.quantity:
            issues.append(
                f"Insufficient stock for {product.name} ({variant.sku}): "
                f"requested {item.quantity}, available {max(available, 0)}."
            )

        unit_price_minor = variant.price_minor
        line_total_minor = unit_price_minor * item.quantity
        subtotal_minor += line_total_minor

        name_snapshot = f"{product.name.strip()} - {variant.label.strip()}"[:200]
        quote_items.append(
            CheckoutQuoteItem(
                variant_id=variant.id,
                name_snapshot=name_snapshot,
                quantity=item.quantity,
                unit_price_minor=unit_price_minor,
                line_total_minor=line_total_minor,
                currency=variant.currency,
            )
        )

    _validate_min_order_amount(
        subtotal_minor=subtotal_minor,
        serviceable_pincode=serviceable_pincode,
        pincode=address.pincode,
    )

    delivery_fee_minor = serviceable_pincode.delivery_fee_minor
    total_minor = subtotal_minor + delivery_fee_minor
    amount_due_minor = total_minor

    quote = CheckoutQuote(
        user_id=user_id,
        address_id=address_id,
        slot_id=resolved_slot_id,
        slot_snapshot=slot_snapshot,
        currency="INR",
        subtotal_minor=subtotal_minor,
        discount_minor=0,
        delivery_fee_minor=delivery_fee_minor,
        tax_minor=0,
        total_minor=total_minor,
        wallet_applied_minor=0,
        amount_due_minor=amount_due_minor,
        issues=issues,
        expires_at=current_now + effective_settings.quote_ttl,
        created_at=current_now,
        items=quote_items,
    )
    session.add(quote)
    session.flush()
    return quote


def create_order_from_cart(
    session: Session,
    *,
    user_id: uuid.UUID,
    address_id: uuid.UUID,
    payment_method: str,
    idempotency_key: str,
    quote_id: uuid.UUID | None = None,
    slot_id: str | None = None,
    coupon_code: str | None = None,
    wallet_amount_minor: int | None = None,
    provider: str | None = None,
    now: datetime | None = None,
    settings: Settings | None = None,
) -> OrderCreationResult:
    """Atomically validate cart, reserve inventory, and create an idempotent order."""
    current_now = _resolve_now(now)
    effective_settings = settings or get_settings()

    normalized_method = payment_method.strip().lower()
    if not normalized_method or len(normalized_method) > _PAYMENT_METHOD_MAX_LEN:
        raise ValidationDomainError(
            f"Payment method must be between 1 and {_PAYMENT_METHOD_MAX_LEN} characters."
        )

    clean_provider: str | None = None
    if provider is not None:
        clean_provider = provider.strip() or None
        if clean_provider is not None and len(clean_provider) > _PROVIDER_MAX_LEN:
            raise ValidationDomainError(
                f"Payment provider must not exceed {_PROVIDER_MAX_LEN} characters."
            )

    clean_key = idempotency_key.strip()
    if not clean_key or len(clean_key) > _IDEMPOTENCY_KEY_MAX_LEN:
        raise ValidationDomainError(
            f"Idempotency key must be between 1 and {_IDEMPOTENCY_KEY_MAX_LEN} characters."
        )

    requested_slot_id = _parse_optional_slot_id(slot_id)

    unsupported_fields: list[dict[str, str]] = []
    if coupon_code is not None and coupon_code.strip():
        unsupported_fields.append(
            {"field": "coupon_code", "message": "Coupons are not yet supported."}
        )
    if wallet_amount_minor is not None and wallet_amount_minor > 0:
        unsupported_fields.append(
            {
                "field": "wallet_amount_minor",
                "message": "Wallet payments are not yet supported.",
            }
        )
    if unsupported_fields:
        raise ValidationDomainError(
            "Unsupported order request fields.",
            fields=unsupported_fields,
        )

    request_hash = compute_request_hash(
        {
            "user_id": str(user_id),
            "address_id": str(address_id),
            "payment_method": normalized_method,
            "quote_id": str(quote_id) if quote_id is not None else None,
            "slot_id": str(requested_slot_id) if requested_slot_id is not None else None,
            "coupon_code": coupon_code,
            "wallet_amount_minor": wallet_amount_minor,
        }
    )

    def _create_handler() -> tuple[int, dict[str, Any]]:
        _, address = _validate_active_user_and_address(
            session,
            user_id=user_id,
            address_id=address_id,
        )
        serviceable_pincode = _validate_serviceable_pincode(session, pincode=address.pincode)

        effective_slot_id = requested_slot_id
        if quote_id is not None:
            quote = session.get(CheckoutQuote, quote_id)
            if quote is None:
                raise NotFoundError(f"Checkout quote {quote_id} was not found.")
            if quote.user_id != user_id:
                raise AuthorizationError("Checkout quote does not belong to user.")
            if quote.address_id != address_id:
                raise ValidationDomainError(
                    "Checkout quote does not match the selected address.",
                    fields=[{"field": "quote_id", "message": "Quote address mismatch."}],
                )
            if quote.expires_at <= current_now:
                raise ConflictError("Checkout quote has expired.")
            if quote.issues:
                raise ConflictError("Checkout quote contains unresolved availability issues.")
            if (
                requested_slot_id is not None
                and quote.slot_id is not None
                and requested_slot_id != quote.slot_id
            ):
                raise ValidationDomainError(
                    "Selected delivery slot does not match checkout quote.",
                    fields=[
                        {
                            "field": "slot_id",
                            "message": "Delivery slot does not match checkout quote.",
                        }
                    ],
                )
            if effective_slot_id is None and quote.slot_id is not None:
                effective_slot_id = quote.slot_id

        cart = session.scalar(
            select(Cart).where(Cart.user_id == user_id).with_for_update()
        )
        cart_items = (
            list(
                session.scalars(
                    select(CartItem)
                    .where(CartItem.cart_id == cart.id)
                    .order_by(CartItem.variant_id.asc(), CartItem.id.asc())
                )
            )
            if cart is not None
            else []
        )
        if not cart_items:
            committed = session.scalar(
                select(IdempotencyRecord).where(
                    IdempotencyRecord.user_id == user_id,
                    IdempotencyRecord.scope == "orders:create",
                    IdempotencyRecord.idempotency_key == clean_key,
                    IdempotencyRecord.expires_at > current_now,
                )
            )
            if committed is not None:
                if committed.request_hash == request_hash:
                    return committed.response_status, dict(committed.response_body)
                raise IdempotencyConflictError(
                    "Idempotency key reused with a different request payload."
                )
            raise ValidationDomainError("Cart is empty.")

        is_cod = normalized_method == "cod"
        is_upi_qr = normalized_method == "upi_qr"
        store_setting: StoreSetting | None = None
        if is_upi_qr:
            store_setting = session.get(StoreSetting, 1)
            if (
                store_setting is None
                or not store_setting.upi_qr_image_url
                or not store_setting.upi_qr_image_url.strip()
            ):
                raise ConflictError(
                    "UPI QR payment is not currently configured.",
                    code="upi_qr_not_configured",
                )

        ordered_variant_ids = sorted({item.variant_id for item in cart_items})
        variants = {
            variant.id: variant
            for variant in session.scalars(
                select(ProductVariant)
                .where(ProductVariant.id.in_(ordered_variant_ids))
                .options(joinedload(ProductVariant.product).joinedload(Product.category))
            )
        }
        for item in cart_items:
            variant = variants.get(item.variant_id)
            if variant is None:
                raise NotFoundError(f"Product variant {item.variant_id} was not found.")
            product = variant.product
            category = product.category
            if not variant.is_active or product.status != "active" or not category.is_active:
                raise ConflictError(
                    f"Product {product.name} ({variant.sku}) is unavailable for checkout."
                )
            if variant.currency != "INR":
                raise ConflictError(
                    f"Variant {variant.sku} has unsupported currency {variant.currency}."
                )

        balances = {
            balance.variant_id: balance
            for balance in session.scalars(
                select(InventoryBalance)
                .where(InventoryBalance.variant_id.in_(ordered_variant_ids))
                .order_by(InventoryBalance.variant_id.asc())
                .with_for_update()
            )
        }
        for item in cart_items:
            balance = balances.get(item.variant_id)
            available = (balance.on_hand - balance.reserved) if balance is not None else 0
            if balance is None or available < item.quantity:
                variant = variants[item.variant_id]
                raise InsufficientStockError(
                    f"Insufficient stock for {variant.sku}: "
                    f"requested {item.quantity}, available {max(available, 0)}."
                )

        initial_status = "confirmed" if is_cod else "pending_payment"
        initial_payment_status = "cod_pending" if is_cod else "pending"
        subtotal_minor = sum(
            variants[item.variant_id].price_minor * item.quantity for item in cart_items
        )
        _validate_min_order_amount(
            subtotal_minor=subtotal_minor,
            serviceable_pincode=serviceable_pincode,
            pincode=address.pincode,
        )

        reserved_slot_id: uuid.UUID | None = None
        slot_snapshot: dict[str, Any] | None = None
        if effective_slot_id is not None:
            reserved_slot = delivery_service.reserve_delivery_slot(
                session,
                slot_id=effective_slot_id,
                now_utc=current_now,
                commit=False,
            )
            reserved_slot_id = reserved_slot.id
            slot_snapshot = _build_slot_snapshot(reserved_slot)

        delivery_fee_minor = serviceable_pincode.delivery_fee_minor
        total_minor = subtotal_minor + delivery_fee_minor
        amount_due_minor = total_minor
        order_number = (
            f"ORD-{current_now.astimezone(UTC).strftime('%Y%m%d')}-"
            f"{uuid.uuid4().hex[:12].upper()}"
        )
        address_snapshot = {
            "address_id": str(address.id),
            "recipient_name": address.recipient_name,
            "phone": address.phone,
            "line1": address.line1,
            "locality": address.locality,
            "city": address.city,
            "pincode": address.pincode,
            "delivery_note": address.delivery_note,
        }

        reservation_expires_at = current_now + effective_settings.reservation_ttl
        order_reservation_expires_at = reservation_expires_at if is_upi_qr else None

        order = Order(
            order_number=order_number,
            user_id=user_id,
            quote_id=quote_id,
            slot_id=reserved_slot_id,
            slot_snapshot=slot_snapshot,
            status=initial_status,
            payment_status=initial_payment_status,
            payment_method=normalized_method,
            currency="INR",
            subtotal_minor=subtotal_minor,
            discount_minor=0,
            delivery_fee_minor=delivery_fee_minor,
            tax_minor=0,
            total_minor=total_minor,
            wallet_applied_minor=0,
            amount_due_minor=amount_due_minor,
            address_snapshot=address_snapshot,
            reservation_expires_at=order_reservation_expires_at,
            created_at=current_now,
            updated_at=current_now,
        )
        session.add(order)
        session.flush()

        serialized_items: list[dict[str, Any]] = []
        for item in cart_items:
            variant = variants[item.variant_id]
            product = variant.product
            unit_price_minor = variant.price_minor
            line_total_minor = unit_price_minor * item.quantity

            session.add(
                OrderItem(
                    order_id=order.id,
                    variant_id=variant.id,
                    name_snapshot=product.name,
                    sku_snapshot=variant.sku,
                    unit_snapshot=variant.unit,
                    quantity=item.quantity,
                    unit_price_minor=unit_price_minor,
                    line_total_minor=line_total_minor,
                    currency=variant.currency,
                )
            )

            balance = balances[variant.id]
            balance.reserved += item.quantity
            balance.updated_at = current_now

            session.add(
                InventoryReservation(
                    order_id=order.id,
                    variant_id=variant.id,
                    quantity=item.quantity,
                    status="active",
                    expires_at=reservation_expires_at,
                    created_at=current_now,
                    updated_at=current_now,
                )
            )
            session.add(
                InventoryMovement(
                    variant_id=variant.id,
                    movement_type="reserve",
                    delta_on_hand=0,
                    delta_reserved=item.quantity,
                    resulting_on_hand=balance.on_hand,
                    resulting_reserved=balance.reserved,
                    reason=f"Reserved for order {order.order_number}"[:255],
                    actor_user_id=user_id,
                    reference_type="order",
                    reference_id=order.id,
                    created_at=current_now,
                )
            )

            serialized_items.append(
                {
                    "variant_id": str(variant.id),
                    "name_snapshot": product.name,
                    "sku_snapshot": variant.sku,
                    "unit_snapshot": variant.unit,
                    "quantity": item.quantity,
                    "unit_price_minor": unit_price_minor,
                    "line_total_minor": line_total_minor,
                    "currency": variant.currency,
                }
            )

        session.add(
            OrderStatusEvent(
                order_id=order.id,
                from_status=None,
                to_status=order.status,
                reason="Order created",
                actor_user_id=user_id,
                created_at=current_now,
            )
        )
        payment_action: dict[str, Any] | None = None
        if is_upi_qr and store_setting is not None:
            payment_action = {
                "upi_qr_image_url": store_setting.upi_qr_image_url,
                "upi_id": store_setting.upi_id,
                "upi_payee_name": store_setting.upi_payee_name,
            }

        session.add(
            PaymentAttempt(
                order_id=order.id,
                provider=clean_provider,
                payment_method=normalized_method,
                amount_minor=order.amount_due_minor,
                currency=order.currency,
                status=order.payment_status,
                payment_action=payment_action,
                created_at=current_now,
                updated_at=current_now,
            )
        )

        for cart_item in cart_items:
            session.delete(cart_item)

        session.flush()
        response_body: dict[str, Any] = {
            "id": str(order.id),
            "order_number": order.order_number,
            "status": order.status,
            "payment_status": order.payment_status,
            "payment_method": order.payment_method,
            "delivery_fee_minor": order.delivery_fee_minor,
            "total_minor": order.total_minor,
            "amount_due_minor": order.amount_due_minor,
            "currency": order.currency,
            "slot_id": str(order.slot_id) if order.slot_id is not None else None,
            "slot_snapshot": order.slot_snapshot,
            "items": serialized_items,
            "created_at": current_now.isoformat(),
        }
        return 201, response_body

    idem_result = execute_idempotent(
        session,
        user_id=user_id,
        scope="orders:create",
        idempotency_key=clean_key,
        request_hash=request_hash,
        handler=_create_handler,
        ttl=effective_settings.idempotency_ttl,
        now=current_now,
    )

    order_id = uuid.UUID(idem_result.body["id"])
    order = session.scalar(
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items),
            selectinload(Order.status_events),
            selectinload(Order.payment_attempts),
        )
        .execution_options(populate_existing=True)
    )
    if order is None:
        raise NotFoundError(f"Order {order_id} was not found.")

    return OrderCreationResult(
        order=order,
        replayed=idem_result.replayed,
        response_status=idem_result.status_code,
        response_body=idem_result.body,
    )
