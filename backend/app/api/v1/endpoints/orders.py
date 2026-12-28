"""Customer order submission, history, detail, payment proof, and cancellation endpoints."""

import hashlib
import hmac
import time
import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.core.errors import (
    ConflictError,
    DomainError,
    InvalidStateTransitionError,
    NotFoundError,
    ReservationExpiredError,
    ValidationDomainError,
)
from app.db.session import get_db
from app.dependencies.security import (
    rate_limit_order_payment_proof,
    rate_limit_order_proof_imagekit_auth,
    rate_limit_orders,
    require_csrf_origin,
)
from app.models.order import Order
from app.models.user import User
from app.repositories import orders as orders_repo
from app.schemas.admin import ImageKitUploadAuthResponse
from app.schemas.common import Money, PaginatedList
from app.schemas.order import (
    CancelOrderRequest,
    CreateOrderRequest,
    OrderDetail,
    OrderLineItem,
    OrderStatusEventDTO,
    OrderSummary,
    SubmitUpiProofRequest,
)
from app.services import checkout as checkout_service
from app.services import invoices as invoices_service
from app.services import orders as orders_service
from app.services import payments as payments_service

router = APIRouter(prefix="/orders", tags=["orders"])

_PROOF_UPLOAD_AUTH_TTL_SECONDS = 300


def _to_order_summary(order: Order) -> OrderSummary:
    return OrderSummary(
        id=str(order.id),
        number=order.order_number,
        status=order.status,
        payment_status=order.payment_status,
        payment_method=getattr(order, "payment_method", None),
        proof_submitted_at=getattr(order, "proof_submitted_at", None),
        total=Money(amount_minor=order.total_minor, currency=order.currency),
        created_at=order.created_at,
    )


def _optional_money(order: Order, field: str) -> Money | None:
    val = getattr(order, field, None)
    if val is None:
        return None
    return Money(amount_minor=val, currency=order.currency)


def _to_order_detail(order: Order) -> OrderDetail:
    raw_events = sorted(
        getattr(order, "status_events", []) or [],
        key=lambda ev: (ev.created_at, ev.id),
    )
    raw_attempts = sorted(
        getattr(order, "payment_attempts", []) or [],
        key=lambda attempt: (attempt.created_at, attempt.id),
    )
    latest_payment_action = (
        dict(raw_attempts[-1].payment_action)
        if raw_attempts and isinstance(raw_attempts[-1].payment_action, dict)
        else None
    )
    return OrderDetail(
        id=str(order.id),
        number=order.order_number,
        status=order.status,
        payment_status=order.payment_status,
        total=Money(amount_minor=order.total_minor, currency=order.currency),
        created_at=order.created_at,
        payment_method=getattr(order, "payment_method", None),
        subtotal=_optional_money(order, "subtotal_minor"),
        discount=_optional_money(order, "discount_minor"),
        delivery_fee=_optional_money(order, "delivery_fee_minor"),
        tax=_optional_money(order, "tax_minor"),
        wallet_applied=_optional_money(order, "wallet_applied_minor"),
        amount_due=_optional_money(order, "amount_due_minor"),
        address_snapshot=getattr(order, "address_snapshot", None),
        slot_id=(
            str(order.slot_id)
            if getattr(order, "slot_id", None) is not None
            else None
        ),
        slot_snapshot=getattr(order, "slot_snapshot", None),
        cancellation_reason=getattr(order, "cancellation_reason", None),
        reservation_expires_at=getattr(order, "reservation_expires_at", None),
        upi_utr=getattr(order, "upi_utr", None),
        upi_screenshot_url=getattr(order, "upi_screenshot_url", None),
        proof_submitted_at=getattr(order, "proof_submitted_at", None),
        payment_action=latest_payment_action,
        status_events=[
            OrderStatusEventDTO(
                id=str(ev.id),
                from_status=ev.from_status,
                to_status=ev.to_status,
                reason=ev.reason,
                created_at=ev.created_at,
            )
            for ev in raw_events
        ],
        items=[
            OrderLineItem(
                variant_id=str(item.variant_id),
                name=item.name_snapshot,
                unit=getattr(item, "unit_snapshot", None),
                sku=getattr(item, "sku_snapshot", None),
                quantity=item.quantity,
                unit_price=Money(amount_minor=item.unit_price_minor, currency=item.currency),
                line_total=Money(amount_minor=item.line_total_minor, currency=item.currency),
            )
            for item in order.items
        ],
    )


def _run_create_order_sync(
    sync_db: Session,
    *,
    user_id: uuid.UUID,
    address_id: uuid.UUID,
    payment_method: str,
    idempotency_key: str,
    quote_id: uuid.UUID | None,
    slot_id: str | None = None,
    coupon_code: str | None = None,
    wallet_amount_minor: int | None = None,
) -> tuple[int, OrderDetail]:
    result = checkout_service.create_order_from_cart(
        sync_db,
        user_id=user_id,
        address_id=address_id,
        payment_method=payment_method,
        idempotency_key=idempotency_key,
        quote_id=quote_id,
        slot_id=slot_id,
        coupon_code=coupon_code,
        wallet_amount_minor=wallet_amount_minor,
    )
    return result.response_status, _to_order_detail(result.order)


def _run_cancel_order_sync(
    sync_db: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str,
) -> OrderDetail:
    order = orders_service.cancel_order(
        sync_db,
        order_id=order_id,
        actor_user_id=actor_user_id,
        reason=reason,
    )
    return _to_order_detail(order)


@router.post(
    "",
    response_model=OrderDetail,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf_origin), Depends(rate_limit_orders)],
)
def create_order(
    payload: CreateOrderRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> JSONResponse:
    """Create an idempotent order from the customer's cart."""
    if not idempotency_key or not idempotency_key.strip():
        raise ValidationDomainError(
            "Idempotency-Key header is required.",
            fields=[{"field": "Idempotency-Key", "message": "Header is required."}],
        )

    try:
        parsed_address_id = uuid.UUID(payload.address_id)
    except ValueError as exc:
        raise ValidationDomainError(
            "Invalid address_id.",
            fields=[{"field": "address_id", "message": "Must be a valid UUID."}],
        ) from exc

    parsed_quote_id: uuid.UUID | None = None
    if payload.quote_id:
        try:
            parsed_quote_id = uuid.UUID(payload.quote_id)
        except ValueError as exc:
            raise ValidationDomainError(
                "Invalid quote_id.",
                fields=[{"field": "quote_id", "message": "Must be a valid UUID."}],
            ) from exc

    response_status, detail = _run_create_order_sync(
        db,
        user_id=current_user.id,
        address_id=parsed_address_id,
        payment_method=payload.payment_method,
        idempotency_key=idempotency_key.strip(),
        quote_id=parsed_quote_id,
        slot_id=payload.slot_id,
        coupon_code=payload.coupon_code,
        wallet_amount_minor=payload.wallet_amount_minor,
    )
    db.commit()
    return JSONResponse(status_code=response_status, content=detail.model_dump(mode="json"))


@router.get("", response_model=PaginatedList[OrderSummary])
def list_orders(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    cursor: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
) -> PaginatedList[OrderSummary]:
    """List the authenticated customer's orders with cursor pagination."""
    rows, next_cursor = orders_repo.list_user_orders(
        db,
        current_user.id,
        cursor=cursor,
        limit=limit,
    )
    return PaginatedList(
        items=[_to_order_summary(order) for order in rows],
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )


@router.get("/{order_id}", response_model=OrderDetail)
def get_order_by_id(
    order_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderDetail:
    """Return a single order belonging to the authenticated customer."""
    try:
        parsed_order_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    order = orders_repo.get_user_order_by_id(db, current_user.id, parsed_order_id)
    if order is None:
        raise NotFoundError(f"Order {order_id} not found")
    return _to_order_detail(order)


@router.get("/{order_id}/invoice")
def download_order_invoice(
    order_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Download an HTML Order Receipt rendered from immutable order snapshots."""
    try:
        parsed_order_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    order = orders_repo.get_user_order_by_id(db, current_user.id, parsed_order_id)
    if order is None:
        raise NotFoundError(f"Order {order_id} not found")

    html_content = invoices_service.render_order_receipt_html(order)
    filename = invoices_service.get_receipt_filename(order.order_number)
    return Response(
        content=html_content,
        media_type="text/html; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.post(
    "/{order_id}/cancel",
    response_model=OrderDetail,
    dependencies=[Depends(require_csrf_origin)],
)
def cancel_order(
    order_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    payload: CancelOrderRequest | None = None,
) -> OrderDetail:
    """Cancel an order before packed status."""
    try:
        parsed_order_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    if payload and payload.reason is not None and not payload.reason.strip():
        raise ValidationDomainError(
            "Cancellation reason cannot be blank.",
            fields=[{"field": "reason", "message": "Reason cannot be blank."}],
        )

    reason = (
        payload.reason.strip()
        if payload and payload.reason is not None
        else "Customer requested cancellation"
    )
    detail = _run_cancel_order_sync(
        db,
        order_id=parsed_order_id,
        actor_user_id=current_user.id,
        reason=reason,
    )
    db.commit()
    return detail


@router.post(
    "/{order_id}/payment-proof/imagekit-auth",
    response_model=ImageKitUploadAuthResponse,
    dependencies=[Depends(require_csrf_origin), Depends(rate_limit_order_proof_imagekit_auth)],
)
def create_payment_proof_imagekit_auth(
    order_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ImageKitUploadAuthResponse:
    """Issue a short-lived scoped ImageKit upload signature for customer UPI payment proof."""
    try:
        parsed_order_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    order = orders_repo.get_user_order_by_id(db, current_user.id, parsed_order_id)
    if order is None:
        raise NotFoundError(f"Order {order_id} not found")

    if (
        order.payment_method != "upi_qr"
        or order.status != "pending_payment"
        or order.payment_status not in {"pending", "authorized"}
    ):
        raise InvalidStateTransitionError(
            f"Order {order.order_number} is not eligible for UPI payment proof upload."
        )

    if order.proof_submitted_at is not None:
        raise ConflictError(
            "Payment proof has already been submitted for this order.",
            code="proof_already_submitted",
        )

    now = datetime.now(UTC)
    if order.reservation_expires_at is not None and order.reservation_expires_at <= now:
        raise ReservationExpiredError("Reservation window for this order has expired.")

    settings = get_settings()
    public_key = (settings.imagekit_public_key or "").strip()
    private_key = (settings.imagekit_private_key or "").strip()
    url_endpoint = (settings.imagekit_url_endpoint or "").strip().rstrip("/")

    if not public_key or not private_key or not url_endpoint:
        raise DomainError(
            "ImageKit upload is not configured. Set IMAGEKIT_PUBLIC_KEY, "
            "IMAGEKIT_PRIVATE_KEY, and IMAGEKIT_URL_ENDPOINT.",
            code="imagekit_not_configured",
            status_code=503,
        )

    if not url_endpoint.startswith("https://"):
        raise DomainError(
            "IMAGEKIT_URL_ENDPOINT must be an HTTPS URL.",
            code="imagekit_not_configured",
            status_code=503,
        )

    token = str(uuid.uuid4())
    expire = int(time.time()) + _PROOF_UPLOAD_AUTH_TTL_SECONDS
    signature_payload = f"{token}{expire}".encode()
    signature = hmac.new(
        private_key.encode("utf-8"),
        signature_payload,
        hashlib.sha1,
    ).hexdigest()

    return ImageKitUploadAuthResponse(
        token=token,
        expire=expire,
        signature=signature,
        public_key=public_key,
        url_endpoint=url_endpoint,
        folder=f"/annapurna/payment-proofs/{order.id}",
    )


@router.post(
    "/{order_id}/payment-proof",
    response_model=OrderDetail,
    dependencies=[Depends(require_csrf_origin), Depends(rate_limit_order_payment_proof)],
)
def submit_order_payment_proof(
    order_id: str,
    payload: SubmitUpiProofRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderDetail:
    """Submit customer UPI payment proof (12-digit UTR and/or screenshot URL)."""
    try:
        parsed_order_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    order = payments_service.submit_upi_payment_proof(
        db,
        order_id=parsed_order_id,
        actor_user_id=current_user.id,
        upi_utr=payload.upi_utr,
        upi_screenshot_url=payload.upi_screenshot_url,
    )
    db.commit()
    return _to_order_detail(order)
