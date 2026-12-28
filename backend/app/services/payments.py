"""Domain services for payment state validation, COD capture, and webhook deduplication."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings, get_settings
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
from app.schemas.settings import validate_https_media_url
from app.services import audit as audit_service
from app.services import delivery as delivery_service
from app.services.orders import (
    capture_order_reservations,
    release_order_reservations,
    transition_order_status,
)

_UTR_PATTERN = re.compile(r"^[0-9]{12}$")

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


def _reload_order_with_relations(session: Session, order: Order) -> Order:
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


def submit_upi_payment_proof(
    session: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    upi_utr: str | None = None,
    upi_screenshot_url: str | None = None,
    now: datetime | None = None,
    settings: Settings | None = None,
) -> Order:
    """Validate and record customer UPI payment proof (12-digit UTR and/or screenshot)."""
    current_now = _resolve_now(now)
    effective_settings = settings or get_settings()

    clean_utr = upi_utr.strip() or None if upi_utr is not None else None
    clean_url = upi_screenshot_url.strip() or None if upi_screenshot_url is not None else None

    if clean_utr is not None and not _UTR_PATTERN.fullmatch(clean_utr):
        raise ValidationDomainError(
            "upi_utr must be a 12-digit numeric UTR.",
            fields=[{"field": "upi_utr", "message": "Must be a 12-digit numeric UTR."}],
        )

    if clean_url is not None:
        try:
            clean_url = validate_https_media_url(clean_url, field_name="upi_screenshot_url")
        except ValueError as exc:
            raise ValidationDomainError(
                str(exc),
                fields=[{"field": "upi_screenshot_url", "message": str(exc)}],
            ) from exc

        endpoint = (effective_settings.imagekit_url_endpoint or "").strip().rstrip("/")
        if endpoint:
            expected_prefix = f"{endpoint}/annapurna/payment-proofs/{order_id}/"
            parsed_clean = urlparse(clean_url)
            parsed_endpoint = urlparse(endpoint)
            endpoint_path_prefix = (
                f"{parsed_endpoint.path.rstrip('/')}/annapurna/payment-proofs/{order_id}/"
            )
            path_remainder = (
                parsed_clean.path[len(endpoint_path_prefix) :]
                if parsed_clean.path.startswith(endpoint_path_prefix)
                else ""
            )
            if (
                not clean_url.startswith(expected_prefix)
                or not path_remainder.strip("/")
                or path_remainder.endswith("/")
            ):
                raise ValidationDomainError(
                    "Payment screenshot URL must reference a file inside this order's "
                    "ImageKit folder.",
                    fields=[
                        {
                            "field": "upi_screenshot_url",
                            "message": (
                                "Screenshot URL must start with the configured "
                                "ImageKit endpoint and order proof folder and include a filename."
                            ),
                        }
                    ],
                )

    if clean_utr is None and clean_url is None:
        raise ValidationDomainError(
            "Provide either a 12-digit UTR or a payment screenshot.",
            fields=[
                {
                    "field": "upi_utr",
                    "message": "Provide either a 12-digit UTR or a payment screenshot.",
                }
            ],
        )

    order = session.scalar(select(Order).where(Order.id == order_id).with_for_update())
    if order is None or order.user_id != actor_user_id:
        raise NotFoundError(f"Order {order_id} was not found.")

    if (
        order.payment_method != "upi_qr"
        or order.status != "pending_payment"
        or order.payment_status not in {"pending", "authorized"}
    ):
        raise InvalidStateTransitionError(
            f"Order {order.order_number} is not eligible for UPI payment proof submission."
        )

    if order.proof_submitted_at is not None:
        raise ConflictError(
            "Payment proof has already been submitted for this order.",
            code="proof_already_submitted",
        )

    if order.reservation_expires_at is not None and order.reservation_expires_at <= current_now:
        raise ReservationExpiredError(
            "Reservation window for this order has expired."
        )

    attempts = list(
        session.scalars(
            select(PaymentAttempt)
            .where(PaymentAttempt.order_id == order.id)
            .order_by(PaymentAttempt.created_at.asc(), PaymentAttempt.id.asc())
            .with_for_update()
        )
    )

    order.upi_utr = clean_utr
    order.upi_screenshot_url = clean_url
    order.proof_submitted_at = current_now
    order.updated_at = current_now

    proof_payload: dict[str, Any] = {
        "upi_utr": clean_utr,
        "upi_screenshot_url": clean_url,
        "proof_submitted_at": current_now.isoformat(),
    }
    if attempts:
        latest_attempt = attempts[-1]
        merged_action = dict(latest_attempt.payment_action or {})
        merged_action.update(proof_payload)
        latest_attempt.payment_action = merged_action
        latest_attempt.updated_at = current_now
    else:
        session.add(
            PaymentAttempt(
                order_id=order.id,
                provider=None,
                payment_method="upi_qr",
                amount_minor=order.amount_due_minor,
                currency=order.currency,
                status=order.payment_status,
                payment_action=proof_payload,
                created_at=current_now,
                updated_at=current_now,
            )
        )

    session.add(
        OrderStatusEvent(
            order_id=order.id,
            from_status="pending_payment",
            to_status="pending_payment",
            reason="Customer submitted UPI payment proof",
            actor_user_id=actor_user_id,
            created_at=current_now,
        )
    )
    session.flush()
    return _reload_order_with_relations(session, order)


def _prepare_upi_admin_action(
    session: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str | None,
    default_reason: str,
    target_payment_status: str,
    action_label: str,
) -> tuple[str, Order, list[PaymentAttempt]]:
    clean_reason = reason.strip() if reason and reason.strip() else default_reason
    if len(clean_reason) > _REASON_MAX_LEN:
        raise ValidationDomainError(
            f"Reason must not exceed {_REASON_MAX_LEN} characters."
        )

    actor = session.get(User, actor_user_id)
    if actor is None or actor.role != "admin" or actor.status != "active":
        raise AuthorizationError(f"Only active admin users can {action_label} UPI payments.")

    order = session.scalar(select(Order).where(Order.id == order_id).with_for_update())
    if order is None:
        raise NotFoundError(f"Order {order_id} was not found.")

    if (
        order.payment_method != "upi_qr"
        or order.status != "pending_payment"
        or order.payment_status not in {"pending", "authorized"}
    ):
        raise InvalidStateTransitionError(
            f"Order {order.order_number} is not eligible for UPI payment {action_label}."
        )
    validate_payment_transition(order.payment_status, target_payment_status)

    attempts = list(
        session.scalars(
            select(PaymentAttempt)
            .where(PaymentAttempt.order_id == order.id)
            .order_by(PaymentAttempt.created_at.asc(), PaymentAttempt.id.asc())
            .with_for_update()
        )
    )
    return clean_reason, order, attempts


def confirm_upi_payment(
    session: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str | None = None,
    now: datetime | None = None,
) -> Order:
    """Verify and capture a UPI QR order payment as an active admin, confirming the order."""
    current_now = _resolve_now(now)
    clean_reason, order, attempts = _prepare_upi_admin_action(
        session,
        order_id=order_id,
        actor_user_id=actor_user_id,
        reason=reason,
        default_reason="UPI payment confirmed by admin",
        target_payment_status="captured",
        action_label="confirm",
    )

    if (
        order.proof_submitted_at is None
        and order.reservation_expires_at is not None
        and order.reservation_expires_at <= current_now
    ):
        raise ReservationExpiredError(
            "Cannot confirm UPI payment after reservation has expired without proof."
        )

    capture_order_reservations(
        session,
        order_id=order.id,
        actor_user_id=actor_user_id,
        reason=f"UPI confirmation: {clean_reason}",
        enforce_expiry=False,
        now=current_now,
    )

    order.payment_status = "captured"
    order.status = "confirmed"
    order.updated_at = current_now

    confirm_meta: dict[str, Any] = {
        "confirmed_by": str(actor_user_id),
        "confirmed_at": current_now.isoformat(),
        "reason": clean_reason,
    }
    if attempts:
        latest_attempt = attempts[-1]
        validate_payment_transition(latest_attempt.status, "captured")
        merged_action = dict(latest_attempt.payment_action or {})
        merged_action.update(confirm_meta)
        latest_attempt.status = "captured"
        latest_attempt.payment_action = merged_action
        latest_attempt.updated_at = current_now
    else:
        session.add(
            PaymentAttempt(
                order_id=order.id,
                provider=None,
                payment_method="upi_qr",
                amount_minor=order.amount_due_minor,
                currency=order.currency,
                status="captured",
                payment_action=confirm_meta,
                created_at=current_now,
                updated_at=current_now,
            )
        )

    event_reason = f"UPI payment confirmed: {clean_reason}"[:_REASON_MAX_LEN]
    session.add(
        OrderStatusEvent(
            order_id=order.id,
            from_status="pending_payment",
            to_status="confirmed",
            reason=event_reason,
            actor_user_id=actor_user_id,
            created_at=current_now,
        )
    )
    audit_service.record_audit_event_safe(
        session,
        actor_user_id=actor_user_id,
        action="order.upi_payment.confirmed",
        entity_type="order",
        entity_id=str(order.id),
        payload={
            "order_number": order.order_number,
            "reason": clean_reason,
            "upi_utr": order.upi_utr,
        },
    )
    session.flush()
    return _reload_order_with_relations(session, order)


def reject_upi_payment(
    session: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str | None = None,
    now: datetime | None = None,
) -> Order:
    """Reject a UPI QR order payment as an active admin, cancelling and releasing stock/slot."""
    current_now = _resolve_now(now)
    clean_reason, order, attempts = _prepare_upi_admin_action(
        session,
        order_id=order_id,
        actor_user_id=actor_user_id,
        reason=reason,
        default_reason="UPI payment rejected by admin",
        target_payment_status="failed",
        action_label="reject",
    )

    release_order_reservations(
        session,
        order_id=order.id,
        actor_user_id=actor_user_id,
        reason=f"UPI rejection: {clean_reason}",
        now=current_now,
    )
    if order.slot_id is not None:
        delivery_service.release_delivery_slot(
            session,
            slot_id=order.slot_id,
            commit=False,
        )

    order.status = "cancelled"
    order.payment_status = "failed"
    order.cancellation_reason = clean_reason
    order.updated_at = current_now

    reject_meta: dict[str, Any] = {
        "rejected_by": str(actor_user_id),
        "rejected_at": current_now.isoformat(),
        "reason": clean_reason,
    }
    if attempts:
        latest_attempt = attempts[-1]
        validate_payment_transition(latest_attempt.status, "failed")
        merged_action = dict(latest_attempt.payment_action or {})
        merged_action.update(reject_meta)
        latest_attempt.status = "failed"
        latest_attempt.payment_action = merged_action
        latest_attempt.updated_at = current_now
    else:
        session.add(
            PaymentAttempt(
                order_id=order.id,
                provider=None,
                payment_method="upi_qr",
                amount_minor=order.amount_due_minor,
                currency=order.currency,
                status="failed",
                payment_action=reject_meta,
                created_at=current_now,
                updated_at=current_now,
            )
        )

    event_reason = f"UPI payment rejected: {clean_reason}"[:_REASON_MAX_LEN]
    session.add(
        OrderStatusEvent(
            order_id=order.id,
            from_status="pending_payment",
            to_status="cancelled",
            reason=event_reason,
            actor_user_id=actor_user_id,
            created_at=current_now,
        )
    )
    audit_service.record_audit_event_safe(
        session,
        actor_user_id=actor_user_id,
        action="order.upi_payment.rejected",
        entity_type="order",
        entity_id=str(order.id),
        payload={
            "order_number": order.order_number,
            "reason": clean_reason,
        },
    )
    session.flush()
    return _reload_order_with_relations(session, order)
