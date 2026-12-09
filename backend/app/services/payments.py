"""Domain services for payment state validation, COD capture, and webhook deduplication."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import (
    AuthorizationError,
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    ReservationExpiredError,
    ValidationDomainError,
)
from app.models.inventory_reservation import InventoryReservation
from app.models.order import Order
from app.models.order_event import OrderStatusEvent
from app.models.payment import PaymentAttempt
from app.models.payment_event import PaymentEvent
from app.models.user import User
from app.services.orders import (
    capture_order_reservations,
    release_order_reservations,
    transition_order_status,
)

PAYMENT_STATUSES = frozenset(
    {
        "pending",
        "authorized",
        "captured",
        "failed",
        "cod_pending",
        "refunded",
        "partially_refunded",
    }
)

ALLOWED_PAYMENT_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"authorized", "captured", "failed"}),
    "authorized": frozenset({"captured", "failed"}),
    "cod_pending": frozenset({"captured", "failed"}),
    "captured": frozenset({"refunded", "partially_refunded"}),
    "partially_refunded": frozenset({"refunded", "partially_refunded"}),
    "failed": frozenset(),
    "refunded": frozenset(),
}

_PROVIDER_MAX_LEN = 64
_PROVIDER_EVENT_ID_MAX_LEN = 128
_EVENT_TYPE_MAX_LEN = 64
_REASON_MAX_LEN = 500


@dataclass(frozen=True)
class WebhookProcessResult:
    """Outcome of processing or deduplicating an incoming payment webhook event."""

    event: PaymentEvent
    deduplicated: bool
    applied: bool


def _resolve_now(now: datetime | None) -> datetime:
    if now is None:
        return datetime.now(UTC)
    if now.tzinfo is None:
        return now.replace(tzinfo=UTC)
    return now


def validate_payment_transition(from_status: str, to_status: str) -> None:
    """Validate that a payment status transition is permitted."""
    allowed = ALLOWED_PAYMENT_TRANSITIONS.get(from_status)
    if allowed is None or to_status not in allowed:
        raise InvalidStateTransitionError(
            f"Cannot transition payment status from {from_status!r} to {to_status!r}."
        )


def _prepare_cod_order_and_attempts(
    session: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str,
    target_payment_status: str,
    action_label: str,
) -> tuple[str, Order, list[PaymentAttempt]]:
    """Validate reason, active admin, and locked COD order/attempts for capture or refusal."""
    clean_reason = reason.strip()
    if not clean_reason:
        raise ValidationDomainError(f"Reason is required to {action_label} COD payment.")
    if len(clean_reason) > _REASON_MAX_LEN:
        raise ValidationDomainError(
            f"Reason must not exceed {_REASON_MAX_LEN} characters."
        )

    actor = session.get(User, actor_user_id)
    if actor is None or actor.role != "admin" or actor.status != "active":
        raise AuthorizationError(f"Only active admin users can {action_label} COD payments.")

    order = session.scalar(select(Order).where(Order.id == order_id).with_for_update())
    if order is None:
        raise NotFoundError(f"Order {order_id} was not found.")

    if (
        order.payment_method != "cod"
        or order.status in {"cancelled", "failed", "delivered"}
        or order.payment_status != "cod_pending"
    ):
        raise InvalidStateTransitionError(
            f"Order {order.order_number} is not eligible for COD payment {action_label}."
        )
    validate_payment_transition(order.payment_status, target_payment_status)

    attempts = list(
        session.scalars(
            select(PaymentAttempt)
            .where(PaymentAttempt.order_id == order.id)
            .order_by(PaymentAttempt.id.asc())
            .with_for_update()
        )
    )
    return clean_reason, order, attempts


def _record_cod_payment_attempt(
    session: Session,
    *,
    order: Order,
    attempts: list[PaymentAttempt],
    target_status: str,
    action_payload: dict[str, str],
    current_now: datetime,
) -> None:
    if attempts:
        latest_attempt = max(attempts, key=lambda item: (item.created_at, item.id))
        validate_payment_transition(latest_attempt.status, target_status)
        latest_attempt.status = target_status
        latest_attempt.payment_action = action_payload
        latest_attempt.updated_at = current_now
    else:
        session.add(
            PaymentAttempt(
                order_id=order.id,
                provider=None,
                payment_method="cod",
                amount_minor=order.amount_due_minor,
                currency=order.currency,
                status=target_status,
                payment_action=action_payload,
                created_at=current_now,
                updated_at=current_now,
            )
        )


def capture_cod_payment(
    session: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str,
    now: datetime | None = None,
) -> Order:
    """Capture COD payment as an active admin, recording actor, timestamp, and reason."""
    current_now = _resolve_now(now)
    clean_reason, order, attempts = _prepare_cod_order_and_attempts(
        session,
        order_id=order_id,
        actor_user_id=actor_user_id,
        reason=reason,
        target_payment_status="captured",
        action_label="capture",
    )

    capture_order_reservations(
        session,
        order_id=order.id,
        actor_user_id=actor_user_id,
        reason=f"COD capture: {clean_reason}",
        enforce_expiry=False,
        now=current_now,
    )

    order.payment_status = "captured"
    order.updated_at = current_now

    action_payload = {
        "captured_by": str(actor_user_id),
        "captured_at": current_now.isoformat(),
        "reason": clean_reason,
    }
    _record_cod_payment_attempt(
        session,
        order=order,
        attempts=attempts,
        target_status="captured",
        action_payload=action_payload,
        current_now=current_now,
    )

    event_reason = f"COD payment captured: {clean_reason}"[:_REASON_MAX_LEN]
    session.add(
        OrderStatusEvent(
            order_id=order.id,
            from_status=order.status,
            to_status=order.status,
            reason=event_reason,
            actor_user_id=actor_user_id,
            created_at=current_now,
        )
    )
    session.flush()
    return order


def refuse_cod_payment(
    session: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str,
    now: datetime | None = None,
) -> Order:
    """Refuse/fail COD collection as an active admin, releasing inventory reservations."""
    current_now = _resolve_now(now)
    clean_reason, order, attempts = _prepare_cod_order_and_attempts(
        session,
        order_id=order_id,
        actor_user_id=actor_user_id,
        reason=reason,
        target_payment_status="failed",
        action_label="refuse",
    )

    release_order_reservations(
        session,
        order_id=order.id,
        actor_user_id=actor_user_id,
        reason=f"COD refusal: {clean_reason}",
        now=current_now,
    )

    previous_status = order.status
    order.status = "failed"
    order.payment_status = "failed"
    order.cancellation_reason = clean_reason
    order.updated_at = current_now

    action_payload = {
        "refused_by": str(actor_user_id),
        "refused_at": current_now.isoformat(),
        "reason": clean_reason,
    }
    _record_cod_payment_attempt(
        session,
        order=order,
        attempts=attempts,
        target_status="failed",
        action_payload=action_payload,
        current_now=current_now,
    )

    event_reason = f"COD payment refused: {clean_reason}"[:_REASON_MAX_LEN]
    session.add(
        OrderStatusEvent(
            order_id=order.id,
            from_status=previous_status,
            to_status="failed",
            reason=event_reason,
            actor_user_id=actor_user_id,
            created_at=current_now,
        )
    )
    session.flush()
    return order


def process_payment_webhook(
    session: Session,
    *,
    provider: str,
    provider_event_id: str,
    event_type: str,
    payload: dict[str, Any],
    payment_attempt_id: uuid.UUID | None = None,
    provider_order_id: str | None = None,
    amount_minor: int | None = None,
    currency: str | None = None,
    now: datetime | None = None,
) -> WebhookProcessResult:
    """Atomically deduplicate and apply a provider-neutral payment webhook event."""
    current_now = _resolve_now(now)

    clean_provider = provider.strip()
    clean_event_id = provider_event_id.strip()
    clean_event_type = event_type.strip().lower()
    clean_provider_order_id = (
        provider_order_id.strip() or None if provider_order_id is not None else None
    )

    if not clean_provider or len(clean_provider) > _PROVIDER_MAX_LEN:
        raise ValidationDomainError(
            f"Provider must be between 1 and {_PROVIDER_MAX_LEN} characters."
        )
    if not clean_event_id or len(clean_event_id) > _PROVIDER_EVENT_ID_MAX_LEN:
        raise ValidationDomainError(
            f"Provider event ID must be between 1 and {_PROVIDER_EVENT_ID_MAX_LEN} characters."
        )
    if not clean_event_type or len(clean_event_type) > _EVENT_TYPE_MAX_LEN:
        raise ValidationDomainError(
            f"Event type must be between 1 and {_EVENT_TYPE_MAX_LEN} characters."
        )
    if payment_attempt_id is None and clean_provider_order_id is None:
        raise ValidationDomainError(
            "Either payment_attempt_id or provider_order_id must be provided."
        )

    event = PaymentEvent(
        payment_attempt_id=None,
        provider=clean_provider,
        provider_event_id=clean_event_id,
        event_type=clean_event_type,
        payload=payload,
        processed_at=None,
        created_at=current_now,
    )
    try:
        with session.begin_nested():
            session.add(event)
            session.flush()
    except IntegrityError:
        existing = session.scalar(
            select(PaymentEvent).where(
                PaymentEvent.provider == clean_provider,
                PaymentEvent.provider_event_id == clean_event_id,
            )
        )
        if existing is None:
            raise
        return WebhookProcessResult(event=existing, deduplicated=True, applied=False)

    if payment_attempt_id is not None:
        target_row = session.execute(
            select(PaymentAttempt.id, PaymentAttempt.order_id).where(
                PaymentAttempt.id == payment_attempt_id
            )
        ).first()
    else:
        target_row = session.execute(
            select(PaymentAttempt.id, PaymentAttempt.order_id).where(
                PaymentAttempt.provider == clean_provider,
                PaymentAttempt.provider_order_id == clean_provider_order_id,
            )
        ).first()

    if target_row is None:
        raise NotFoundError("Matching payment attempt was not found.")
    target_attempt_id, target_order_id = target_row

    order = session.scalar(
        select(Order).where(Order.id == target_order_id).with_for_update()
    )
    if order is None:
        raise NotFoundError(f"Order {target_order_id} was not found.")

    attempt = session.scalar(
        select(PaymentAttempt)
        .where(PaymentAttempt.id == target_attempt_id)
        .with_for_update()
    )
    if attempt is None:
        raise NotFoundError(f"Payment attempt {target_attempt_id} was not found.")

    if amount_minor is not None and amount_minor != attempt.amount_minor:
        raise ConflictError(
            f"Webhook amount {amount_minor} does not match expected {attempt.amount_minor}."
        )
    if currency is not None and currency.strip().upper() != attempt.currency:
        raise ConflictError(
            f"Webhook currency {currency!r} does not match expected {attempt.currency!r}."
        )

    if order.payment_method == "cod" or attempt.payment_method == "cod":
        raise InvalidStateTransitionError("COD orders cannot be transitioned via payment webhooks.")

    if clean_event_type == "payment.authorized":
        if order.status in {"cancelled", "failed"}:
            raise InvalidStateTransitionError(
                f"Cannot authorize payment for order in status {order.status!r}."
            )
        validate_payment_transition(attempt.status, "authorized")
        validate_payment_transition(order.payment_status, "authorized")
        attempt.status = "authorized"
        attempt.updated_at = current_now
        order.payment_status = "authorized"
        order.updated_at = current_now
    elif clean_event_type == "payment.captured":
        if order.status == "cancelled":
            raise InvalidStateTransitionError("Cannot capture payment for a cancelled order.")
        if (
            order.status == "failed"
            or attempt.status == "failed"
            or order.payment_status == "failed"
        ):
            reservations = list(
                session.scalars(
                    select(InventoryReservation)
                    .where(InventoryReservation.order_id == order.id)
                    .order_by(
                        InventoryReservation.variant_id.asc(),
                        InventoryReservation.id.asc(),
                    )
                    .with_for_update()
                )
            )
            for res in reservations:
                if res.status == "expired" or (
                    res.status == "active" and res.expires_at <= current_now
                ):
                    raise ReservationExpiredError(
                        "Cannot capture payment after inventory reservation has expired."
                    )
            raise InvalidStateTransitionError(
                "Cannot capture payment for a failed order or payment attempt."
            )

        validate_payment_transition(attempt.status, "captured")
        validate_payment_transition(order.payment_status, "captured")

        reason_detail = f"Payment captured ({clean_provider}:{clean_event_id})"
        capture_order_reservations(
            session,
            order_id=order.id,
            actor_user_id=None,
            reason=reason_detail,
            enforce_expiry=True,
            now=current_now,
        )

        attempt.status = "captured"
        attempt.updated_at = current_now
        order.payment_status = "captured"
        order.updated_at = current_now
        session.flush()

        if order.status == "pending_payment":
            transition_order_status(
                session,
                order_id=order.id,
                to_status="confirmed",
                actor_user_id=None,
                reason=reason_detail[:_REASON_MAX_LEN],
                now=current_now,
            )
    elif clean_event_type == "payment.failed":
        validate_payment_transition(attempt.status, "failed")
        validate_payment_transition(order.payment_status, "failed")

        attempt.status = "failed"
        attempt.updated_at = current_now
        order.payment_status = "failed"
        order.updated_at = current_now
        session.flush()

        if order.status == "pending_payment":
            reason_detail = f"Payment failed ({clean_provider}:{clean_event_id})"
            transition_order_status(
                session,
                order_id=order.id,
                to_status="failed",
                actor_user_id=None,
                reason=reason_detail[:_REASON_MAX_LEN],
                now=current_now,
            )
    else:
        raise ValidationDomainError(f"Unsupported webhook event type: {clean_event_type!r}.")

    event.payment_attempt_id = attempt.id
    event.processed_at = current_now
    session.flush()
    return WebhookProcessResult(event=event, deduplicated=False, applied=True)
