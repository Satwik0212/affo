"""Unit tests for F14 checkout quote validation and pricing rules."""

import uuid

import pytest
from pydantic import ValidationError

from app.core.errors import ValidationDomainError
from app.schemas.checkout import QuoteRequest
from app.services.checkout import create_checkout_quote


def test_quote_request_rejects_blank_address_and_negative_wallet() -> None:
    with pytest.raises(ValidationError):
        QuoteRequest(address_id="")
    with pytest.raises(ValidationError):
        QuoteRequest(address_id="addr-1", wallet_amount_minor=-1)


@pytest.mark.parametrize(
    ("kwargs", "expected_field"),
    [
        ({"slot_id": "slot-morning"}, "slot_id"),
        ({"coupon_code": "ANNA10"}, "coupon_code"),
        ({"wallet_amount_minor": 500}, "wallet_amount_minor"),
    ],
)
def test_create_checkout_quote_rejects_unsupported_fields(
    kwargs: dict,
    expected_field: str,
) -> None:
    with pytest.raises(ValidationDomainError) as exc_info:
        create_checkout_quote(
            None,  # type: ignore[arg-type]
            user_id=uuid.uuid4(),
            address_id=uuid.uuid4(),
            **kwargs,
        )
    assert exc_info.value.status_code == 422
    assert exc_info.value.fields is not None
    assert any(f["field"] == expected_field for f in exc_info.value.fields)
