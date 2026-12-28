"""Checkout quote endpoint."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.core.errors import ValidationDomainError
from app.db.session import get_db
from app.dependencies.security import rate_limit_checkout_quote, require_csrf_origin
from app.models.store_setting import StoreSetting
from app.models.user import User
from app.schemas.checkout import QuoteLineItem, QuoteRequest, QuoteResponse
from app.schemas.common import Money
from app.schemas.settings import PublicPaymentConfigResponse
from app.services import checkout as checkout_service

router = APIRouter(prefix="/checkout", tags=["checkout"])


@router.get("/payment-config", response_model=PublicPaymentConfigResponse)
def get_public_payment_config(
    db: Annotated[Session, Depends(get_db)],
) -> PublicPaymentConfigResponse:
    """Return public checkout payment configuration (COD + static UPI QR availability)."""
    settings = get_settings()
    store_setting = db.get(StoreSetting, 1)
    qr_url = (
        store_setting.upi_qr_image_url.strip()
        if store_setting is not None and store_setting.upi_qr_image_url
        else None
    )
    enabled = bool(qr_url)
    return PublicPaymentConfigResponse(
        upi_qr_enabled=enabled,
        upi_qr_image_url=qr_url if enabled else None,
        upi_id=store_setting.upi_id if (store_setting is not None and enabled) else None,
        upi_payee_name=(
            store_setting.upi_payee_name if (store_setting is not None and enabled) else None
        ),
        reservation_hold_minutes=settings.inventory_reservation_ttl_minutes,
    )


def _run_quote_sync(
    sync_db: Session,
    *,
    user_id: uuid.UUID,
    address_id: uuid.UUID,
    slot_id: str | None = None,
    coupon_code: str | None = None,
    wallet_amount_minor: int | None = None,
) -> QuoteResponse:
    quote = checkout_service.create_checkout_quote(
        sync_db,
        user_id=user_id,
        address_id=address_id,
        slot_id=slot_id,
        coupon_code=coupon_code,
        wallet_amount_minor=wallet_amount_minor,
    )
    return QuoteResponse(
        quote_id=str(quote.id),
        expires_at=quote.expires_at,
        items=[
            QuoteLineItem(
                variant_id=str(item.variant_id),
                name=item.name_snapshot,
                quantity=item.quantity,
                unit_price=Money(amount_minor=item.unit_price_minor, currency=item.currency),
                line_total=Money(amount_minor=item.line_total_minor, currency=item.currency),
            )
            for item in quote.items
        ],
        subtotal=Money(amount_minor=quote.subtotal_minor, currency=quote.currency),
        discount=Money(amount_minor=quote.discount_minor, currency=quote.currency),
        delivery_fee=Money(amount_minor=quote.delivery_fee_minor, currency=quote.currency),
        tax=Money(amount_minor=quote.tax_minor, currency=quote.currency),
        total=Money(amount_minor=quote.total_minor, currency=quote.currency),
        wallet_applied=Money(amount_minor=quote.wallet_applied_minor, currency=quote.currency),
        amount_due=Money(amount_minor=quote.amount_due_minor, currency=quote.currency),
        issues=list(quote.issues or []),
        slot_id=str(quote.slot_id) if quote.slot_id is not None else None,
        slot_snapshot=dict(quote.slot_snapshot) if quote.slot_snapshot is not None else None,
    )


@router.post(
    "/quote",
    response_model=QuoteResponse,
    dependencies=[Depends(require_csrf_origin), Depends(rate_limit_checkout_quote)],
)
def create_checkout_quote(
    payload: QuoteRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> QuoteResponse | JSONResponse:
    """Compute an authoritative server-side checkout quote for the current cart."""
    try:
        parsed_address_id = uuid.UUID(payload.address_id)
    except ValueError as exc:
        raise ValidationDomainError(
            "Invalid address_id.",
            fields=[{"field": "address_id", "message": "Must be a valid UUID."}],
        ) from exc

    if idempotency_key is not None:
        clean_key = idempotency_key.strip()
        if not clean_key:
            raise ValidationDomainError(
                "Idempotency-Key header cannot be blank.",
                fields=[{"field": "Idempotency-Key", "message": "Header cannot be blank."}],
            )
        request_hash = checkout_service.compute_request_hash(
            {
                "user_id": str(current_user.id),
                "address_id": str(parsed_address_id),
                "slot_id": payload.slot_id,
                "coupon_code": payload.coupon_code,
                "wallet_amount_minor": payload.wallet_amount_minor,
            }
        )

        def _quote_handler() -> tuple[int, dict]:
            resp = _run_quote_sync(
                db,
                user_id=current_user.id,
                address_id=parsed_address_id,
                slot_id=payload.slot_id,
                coupon_code=payload.coupon_code,
                wallet_amount_minor=payload.wallet_amount_minor,
            )
            return 200, resp.model_dump(mode="json")

        idem_res = checkout_service.execute_idempotent(
            db,
            user_id=current_user.id,
            scope="checkout:quote",
            idempotency_key=clean_key,
            request_hash=request_hash,
            handler=_quote_handler,
        )
        db.commit()
        return JSONResponse(status_code=idem_res.status_code, content=idem_res.body)

    response = _run_quote_sync(
        db,
        user_id=current_user.id,
        address_id=parsed_address_id,
        slot_id=payload.slot_id,
        coupon_code=payload.coupon_code,
        wallet_amount_minor=payload.wallet_amount_minor,
    )
    db.commit()
    return response
