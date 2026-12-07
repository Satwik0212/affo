"""Checkout quote endpoint."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.errors import ValidationDomainError
from app.db.session import get_db
from app.dependencies.security import rate_limit_checkout_quote, require_csrf_origin
from app.models.user import User
from app.schemas.checkout import QuoteLineItem, QuoteRequest, QuoteResponse
from app.schemas.common import Money
from app.services import checkout as checkout_service

router = APIRouter(prefix="/checkout", tags=["checkout"])


def _run_quote_sync(
    sync_db: Session,
    *,
    user_id: uuid.UUID,
    address_id: uuid.UUID,
) -> QuoteResponse:
    quote = checkout_service.create_checkout_quote(
        sync_db,
        user_id=user_id,
        address_id=address_id,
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
) -> QuoteResponse:
    """Compute an authoritative server-side checkout quote for the current cart."""
    try:
        parsed_address_id = uuid.UUID(payload.address_id)
    except ValueError as exc:
        raise ValidationDomainError(
            "Invalid address_id.",
            fields=[{"field": "address_id", "message": "Must be a valid UUID."}],
        ) from exc

    response = _run_quote_sync(
        db,
        user_id=current_user.id,
        address_id=parsed_address_id,
    )
    db.commit()
    return response
