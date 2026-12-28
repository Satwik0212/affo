"""Domain services for order state transitions, cancellations, and inventory reservations."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import (
    AuthorizationError,
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    ReservationExpiredError,
    ValidationDomainError,
)
from app.models.inventory import InventoryBalance
from app.models.inventory_movement import InventoryMovement
from app.models.inventory_reservation import InventoryReservation
from app.models.order import Order
from app.models.order_event import OrderStatusEvent
from app.models.payment import PaymentAttempt
from app.services import delivery as delivery_service

ORDER_STATUSES = frozenset(
    {
        "pending_payment",
        "confirmed",
        "processing",
        "packed",
        "out_for_delivery",
        "delivered",
        "cancelled",
        "failed",
    }
)

CANCELLABLE_ORDER_STATUSES = frozenset({"pending_payment", "confirmed", "processing"})

ALLOWED_ORDER_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending_payment": frozenset({"confirmed", "cancelled", "failed"}),
    "confirmed": frozenset({"processing", "packed", "cancelled"}),
    "processing": frozenset({"packed", "cancelled"}),
    "packed": frozenset({"out_for_delivery"}),
    "out_for_delivery": frozenset({"delivered"}),
    "delivered": frozenset(),
    "cancelled": frozenset(),
    "failed": frozenset(),
}

_MOVEMENT_REASON_MAX_LEN = 255
_EVENT_REASON_MAX_LEN = 500


@dataclass(frozen=True)
class ReservationResolutionResult:
    """Outcome of capturing or releasing an order's inventory reservations."""

    order_id: uuid.UUID
    captured_count: int = 0
    released_count: int = 0
    already_resolved: bool = False


def _resolve_now(now: datetime | None) -> datetime:
    if now is None:
        return datetime.now(UTC)
    if now.tzinfo is None:
        return now.replace(tzinfo=UTC)
    return now


def _normalize_optional_reason(reason: str | None) -> str | None:
    if reason is None:
        return None
    stripped = reason.strip()
    if not stripped:
        return None
    if len(stripped) > _EVENT_REASON_MAX_LEN:
        raise ValidationDomainError(
            f"Reason must not exceed {_EVENT_REASON_MAX_LEN} characters."
        )
    return stripped


def _normalize_movement_reason(reason: str) -> str:
    stripped = reason.strip()
    if not stripped:
        raise ValidationDomainError("Inventory movement reason must not be empty.")
    return stripped[:_MOVEMENT_REASON_MAX_LEN]


def _lock_order_for_update(session: Session, order_id: uuid.UUID) -> Order:
    order = session.scalar(select(Order).where(Order.id == order_id).with_for_update())
    if order is None:
        raise NotFoundError(f"Order {order_id} was not found.")
    return order


def _lock_order_reservations_for_update(
    session: Session,
    order_id: uuid.UUID,
) -> list[InventoryReservation]:
    return list(
        session.scalars(
            select(InventoryReservation)
            .where(InventoryReservation.order_id == order_id)
            .order_by(InventoryReservation.variant_id.asc(), InventoryReservation.id.asc())
            .with_for_update()
        )
    )


def _lock_balances_for_update(
    session: Session,
    variant_ids: list[uuid.UUID],
) -> dict[uuid.UUID, InventoryBalance]:
    if not variant_ids:
        return {}
    ordered_ids = sorted(set(variant_ids))
    balances = list(
        session.scalars(
            select(InventoryBalance)
            .where(InventoryBalance.variant_id.in_(ordered_ids))
            .order_by(InventoryBalance.variant_id.asc())
            .with_for_update()
        )
    )
    balance_map = {bal.variant_id: bal for bal in balances}
    for variant_id in ordered_ids:
        if variant_id not in balance_map:
            raise NotFoundError(f"Inventory balance for variant {variant_id} was not found.")
    return balance_map


def capture_order_reservations(
    session: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID | None = None,
    reason: str = "Order reservation captured",
    enforce_expiry: bool = True,
    now: datetime | None = None,
) -> ReservationResolutionResult:
    """Capture active reservations for an order, deducting on_hand and reserved balances."""
    current_now = _resolve_now(now)
    clean_reason = _normalize_movement_reason(reason)

    _lock_order_for_update(session, order_id)
    reservations = _lock_order_reservations_for_update(session, order_id)
    if not reservations:
        return ReservationResolutionResult(
            order_id=order_id,
            captured_count=0,
            already_resolved=True,
        )

    for res in reservations:
        if res.status == "expired":
            raise ReservationExpiredError("Cannot capture an expired inventory reservation.")
        if enforce_expiry and res.status == "active" and res.expires_at <= current_now:
            raise ReservationExpiredError("Cannot capture an expired inventory reservation.")
        if res.status == "released":
            raise InvalidStateTransitionError("Cannot capture a released inventory reservation.")

    active_rows = [res for res in reservations if res.status == "active"]
    if not active_rows:
        return ReservationResolutionResult(
            order_id=order_id,
            captured_count=0,
            already_resolved=True,
        )

    balances = _lock_balances_for_update(session, [res.variant_id for res in active_rows])
    for res in active_rows:
        balance = balances[res.variant_id]
        if balance.reserved < res.quantity or balance.on_hand < res.quantity:
            raise ConflictError(
                f"Inventory balance for variant {res.variant_id} cannot satisfy capture."
            )
        balance.on_hand -= res.quantity
        balance.reserved -= res.quantity
        balance.updated_at = current_now
        res.status = "captured"
        res.resolved_at = current_now
        res.updated_at = current_now
        session.add(
            InventoryMovement(
                variant_id=res.variant_id,
                movement_type="capture",
                delta_on_hand=-res.quantity,
                delta_reserved=-res.quantity,
                resulting_on_hand=balance.on_hand,
                resulting_reserved=balance.reserved,
                reason=clean_reason,
                actor_user_id=actor_user_id,
                reference_type="order",
                reference_id=order_id,
                created_at=current_now,
            )
        )

    session.flush()
    return ReservationResolutionResult(
        order_id=order_id,
        captured_count=len(active_rows),
        already_resolved=False,
    )


def release_order_reservations(
    session: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID | None = None,
    reason: str = "Order reservation released",
    now: datetime | None = None,
) -> ReservationResolutionResult:
    """Release active reservations for an order, guarding against captured reservations."""
    current_now = _resolve_now(now)
    clean_reason = _normalize_movement_reason(reason)

    _lock_order_for_update(session, order_id)
    reservations = _lock_order_reservations_for_update(session, order_id)

    for res in reservations:
        if res.status == "captured":
            raise InvalidStateTransitionError("Cannot release captured inventory reservations.")

    active_rows = [res for res in reservations if res.status == "active"]
    if not active_rows:
        return ReservationResolutionResult(
            order_id=order_id,
            released_count=0,
            already_resolved=True,
        )

    balances = _lock_balances_for_update(session, [res.variant_id for res in active_rows])
    for res in active_rows:
        balance = balances[res.variant_id]
        if balance.reserved < res.quantity:
            raise ConflictError(
                f"Inventory balance for variant {res.variant_id} cannot satisfy release."
            )
        balance.reserved -= res.quantity
        balance.updated_at = current_now
        res.status = "released"
        res.resolved_at = current_now
        res.updated_at = current_now
        session.add(
            InventoryMovement(
                variant_id=res.variant_id,
                movement_type="release",
                delta_on_hand=0,
                delta_reserved=-res.quantity,
                resulting_on_hand=balance.on_hand,
                resulting_reserved=balance.reserved,
                reason=clean_reason,
                actor_user_id=actor_user_id,
                reference_type="order",
                reference_id=order_id,
                created_at=current_now,
            )
        )

    session.flush()
    return ReservationResolutionResult(
        order_id=order_id,
        released_count=len(active_rows),
        already_resolved=False,
    )


def _restock_captured_on_cancel(
    session: Session,
    *,
    order: Order,
    reservations: list[InventoryReservation],
    actor_user_id: uuid.UUID | None,
    reason: str,
    current_now: datetime,
) -> None:
    active_rows = [res for res in reservations if res.status == "active"]
    captured_rows = [res for res in reservations if res.status == "captured"]
    if not active_rows and not captured_rows:
        return

    movement_reason = _normalize_movement_reason(f"Order cancelled: {reason}")
    if active_rows and not captured_rows:
        release_order_reservations(
            session,
            order_id=order.id,
            actor_user_id=actor_user_id,
            reason=movement_reason,
            now=current_now,
        )
        return

    balances = _lock_balances_for_update(
        session,
        [res.variant_id for res in active_rows + captured_rows],
    )
    for res in reservations:
        if res.status == "active":
            balance = balances[res.variant_id]
            if balance.reserved < res.quantity:
                raise ConflictError(
                    f"Inventory balance for variant {res.variant_id} cannot satisfy release."
                )
            balance.reserved -= res.quantity
            balance.updated_at = current_now
            res.status = "released"
            res.resolved_at = current_now
            res.updated_at = current_now
            session.add(
                InventoryMovement(
                    variant_id=res.variant_id,
                    movement_type="release",
                    delta_on_hand=0,
                    delta_reserved=-res.quantity,
                    resulting_on_hand=balance.on_hand,
                    resulting_reserved=balance.reserved,
                    reason=movement_reason,
                    actor_user_id=actor_user_id,
                    reference_type="order",
                    reference_id=order.id,
                    created_at=current_now,
                )
            )
        elif res.status == "captured":
            balance = balances[res.variant_id]
            balance.on_hand += res.quantity
            balance.updated_at = current_now
            session.add(
                InventoryMovement(
                    variant_id=res.variant_id,
                    movement_type="restock",
                    delta_on_hand=res.quantity,
                    delta_reserved=0,
                    resulting_on_hand=balance.on_hand,
                    resulting_reserved=balance.reserved,
                    reason=movement_reason,
                    actor_user_id=actor_user_id,
                    reference_type="order",
                    reference_id=order.id,
                    created_at=current_now,
                )
            )


def transition_order_status(
    session: Session,
    *,
    order_id: uuid.UUID,
    to_status: str,
    actor_user_id: uuid.UUID | None = None,
    reason: str | None = None,
    now: datetime | None = None,
) -> Order:
    """Transition an order to a legal target status and append an OrderStatusEvent."""
    if to_status not in ORDER_STATUSES:
        raise ValidationDomainError(f"Unsupported order status: {to_status!r}.")

    current_now = _resolve_now(now)
    clean_reason = _normalize_optional_reason(reason)

    order = _lock_order_for_update(session, order_id)
    previous_status = order.status
    if to_status not in ALLOWED_ORDER_TRANSITIONS[previous_status]:
        raise InvalidStateTransitionError(
            f"Cannot transition order from {previous_status!r} to {to_status!r}."
        )
    if (
        to_status == "confirmed"
        and previous_status == "pending_payment"
        and order.payment_method == "upi_qr"
        and order.payment_status != "captured"
    ):
        raise InvalidStateTransitionError(
            "UPI QR orders cannot be marked confirmed while payment_status is "
            f"{order.payment_status!r}; confirm UPI payment first."
        )
    if (
        to_status == "delivered"
        and order.payment_method == "cod"
        and order.payment_status != "captured"
    ):
        raise InvalidStateTransitionError(
            "COD orders cannot be marked delivered while payment_status is "
            f"{order.payment_status!r}; capture COD payment first."
        )

    if to_status == "cancelled":
        if clean_reason is None:
            raise ValidationDomainError("Cancellation reason is required.")
        order.cancellation_reason = clean_reason
        if (
            order.payment_method == "upi_qr"
            and order.payment_status in {"pending", "authorized"}
        ):
            order.payment_status = "failed"
            attempts = list(
                session.scalars(
                    select(PaymentAttempt)
                    .where(
                        PaymentAttempt.order_id == order.id,
                        PaymentAttempt.status.in_(("pending", "authorized")),
                    )
                    .order_by(PaymentAttempt.id.asc())
                    .with_for_update()
                )
            )
            for attempt in attempts:
                attempt.status = "failed"
                attempt.updated_at = current_now
        reservations = _lock_order_reservations_for_update(session, order.id)
        _restock_captured_on_cancel(
            session,
            order=order,
            reservations=reservations,
            actor_user_id=actor_user_id,
            reason=clean_reason,
            current_now=current_now,
        )
        if order.slot_id is not None:
            delivery_service.release_delivery_slot(
                session,
                slot_id=order.slot_id,
                commit=False,
            )
    elif to_status == "failed":
        fail_reason = f"Order failed: {clean_reason}" if clean_reason else "Order failed"
        release_order_reservations(
            session,
            order_id=order.id,
            actor_user_id=actor_user_id,
            reason=fail_reason,
            now=current_now,
        )
        if order.slot_id is not None:
            delivery_service.release_delivery_slot(
                session,
                slot_id=order.slot_id,
                commit=False,
            )

    order.status = to_status
    order.updated_at = current_now
    session.add(
        OrderStatusEvent(
            order_id=order.id,
            from_status=previous_status,
            to_status=to_status,
            reason=clean_reason,
            actor_user_id=actor_user_id,
            created_at=current_now,
        )
    )
    session.flush()
    reloaded = session.scalar(
        select(Order)
        .where(Order.id == order.id)
        .options(
            selectinload(Order.items),
            selectinload(Order.status_events),
            selectinload(Order.payment_attempts),
        )
        .execution_options(populate_existing=True)
    )
    return reloaded if reloaded is not None else order


def cancel_order(
    session: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str,
    is_admin: bool = False,
    now: datetime | None = None,
) -> Order:
    """Cancel an order before packed status after validating ownership and non-empty reason."""
    clean_reason = _normalize_optional_reason(reason)
    if clean_reason is None:
        raise ValidationDomainError("Cancellation reason is required.")

    order = _lock_order_for_update(session, order_id)
    if not is_admin and order.user_id != actor_user_id:
        raise AuthorizationError("Not authorized to cancel this order.")
    if order.status not in CANCELLABLE_ORDER_STATUSES:
        raise InvalidStateTransitionError(
            f"Order in status {order.status!r} cannot be cancelled."
        )

    return transition_order_status(
        session,
        order_id=order.id,
        to_status="cancelled",
        actor_user_id=actor_user_id,
        reason=clean_reason,
        now=now,
    )


def expire_stale_reservations(
    session: Session,
    *,
    now: datetime | None = None,
    order_id: uuid.UUID | None = None,
    fail_pending_orders: bool = True,
    limit: int = 100,
) -> int:
    """Expire stale active reservations scoped strictly to pending_payment orders."""
    if limit < 1:
        raise ValidationDomainError("Expiry batch limit must be at least 1.")

    current_now = _resolve_now(now)

    expiry_condition = or_(
        Order.reservation_expires_at <= current_now,
        and_(
            Order.reservation_expires_at.is_(None),
            InventoryReservation.expires_at <= current_now,
        ),
    )

    candidate_stmt = (
        select(InventoryReservation.order_id)
        .join(Order, Order.id == InventoryReservation.order_id)
        .where(
            Order.status == "pending_payment",
            Order.proof_submitted_at.is_(None),
            InventoryReservation.status == "active",
            expiry_condition,
        )
        .distinct()
        .order_by(InventoryReservation.order_id.asc())
        .limit(limit)
    )
    if order_id is not None:
        candidate_stmt = candidate_stmt.where(InventoryReservation.order_id == order_id)

    candidate_order_ids = list(session.scalars(candidate_stmt))
    if not candidate_order_ids:
        return 0

    locked_orders = list(
        session.scalars(
            select(Order)
            .where(
                Order.id.in_(candidate_order_ids),
                Order.status == "pending_payment",
                Order.proof_submitted_at.is_(None),
            )
            .order_by(Order.id.asc())
            .with_for_update(skip_locked=(order_id is None))
        )
    )
    if not locked_orders:
        return 0

    locked_order_ids = [order.id for order in locked_orders]
    orders_by_id = {order.id: order for order in locked_orders}

    attempts_by_order: dict[uuid.UUID, list[PaymentAttempt]] = {}
    if fail_pending_orders:
        locked_attempts = list(
            session.scalars(
                select(PaymentAttempt)
                .where(
                    PaymentAttempt.order_id.in_(locked_order_ids),
                    PaymentAttempt.status.in_(("pending", "authorized")),
                )
                .order_by(PaymentAttempt.id.asc())
                .with_for_update()
            )
        )
        for attempt in locked_attempts:
            attempts_by_order.setdefault(attempt.order_id, []).append(attempt)

    all_active_reservations = list(
        session.scalars(
            select(InventoryReservation)
            .where(
                InventoryReservation.order_id.in_(locked_order_ids),
                InventoryReservation.status == "active",
            )
            .order_by(
                InventoryReservation.order_id.asc(),
                InventoryReservation.variant_id.asc(),
                InventoryReservation.id.asc(),
            )
            .with_for_update()
        )
    )
    def _is_reservation_expired(order: Order, res: InventoryReservation) -> bool:
        if order.reservation_expires_at is not None:
            return order.reservation_expires_at <= current_now
        return res.expires_at <= current_now

    expired_reservations = [
        res
        for res in all_active_reservations
        if _is_reservation_expired(orders_by_id[res.order_id], res)
    ]
    if not expired_reservations:
        return 0

    balances = _lock_balances_for_update(
        session,
        [res.variant_id for res in expired_reservations],
    )
    for res in expired_reservations:
        balance = balances[res.variant_id]
        if balance.reserved < res.quantity:
            raise ConflictError(
                f"Inventory balance for variant {res.variant_id} cannot satisfy expiry."
            )
        balance.reserved -= res.quantity
        balance.updated_at = current_now
        res.status = "expired"
        res.resolved_at = current_now
        res.updated_at = current_now
        session.add(
            InventoryMovement(
                variant_id=res.variant_id,
                movement_type="expire",
                delta_on_hand=0,
                delta_reserved=-res.quantity,
                resulting_on_hand=balance.on_hand,
                resulting_reserved=balance.reserved,
                reason="Inventory reservation expired",
                actor_user_id=None,
                reference_type="order",
                reference_id=res.order_id,
                created_at=current_now,
            )
        )

    if fail_pending_orders:
        orders_with_remaining_active = {
            res.order_id for res in all_active_reservations if res.status == "active"
        }
        for order in locked_orders:
            if (
                order.status == "pending_payment"
                and order.proof_submitted_at is None
                and order.id not in orders_with_remaining_active
            ):
                order.status = "failed"
                order.updated_at = current_now
                if order.payment_status in {"pending", "authorized"}:
                    order.payment_status = "failed"
                for attempt in attempts_by_order.get(order.id, []):
                    attempt.status = "failed"
                    attempt.updated_at = current_now
                if order.slot_id is not None:
                    delivery_service.release_delivery_slot(
                        session,
                        slot_id=order.slot_id,
                        commit=False,
                    )
                session.add(
                    OrderStatusEvent(
                        order_id=order.id,
                        from_status="pending_payment",
                        to_status="failed",
                        reason="Inventory reservation expired",
                        actor_user_id=None,
                        created_at=current_now,
                    )
                )

    session.flush()
    return len(expired_reservations)
