"""Unit and contract tests for OrderDetail and OrderLineItem receipt DTOs."""

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

from app.api.v1.endpoints.orders import _to_order_detail
from app.schemas.common import Money
from app.schemas.order import OrderDetail, OrderLineItem


def test_order_detail_contract_preserves_backward_compatibility() -> None:
    now = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
    detail = OrderDetail(
        id="ord-1",
        number="AFFO-1001",
        status="confirmed",
        payment_status="cod_pending",
        total=Money(amount_minor=14000, currency="INR"),
        created_at=now,
        items=[
            OrderLineItem(
                variant_id="var-1",
                name="Shimla Apple",
                quantity=1,
                unit_price=Money(amount_minor=14000, currency="INR"),
                line_total=Money(amount_minor=14000, currency="INR"),
            )
        ],
    )
    dumped = detail.model_dump(mode="json")
    assert dumped["payment_method"] is None
    assert dumped["subtotal"] is None
    assert dumped["items"][0]["unit"] is None
    assert dumped["items"][0]["sku"] is None
    assert dumped["status_events"] == []


def test_to_order_detail_maps_all_persisted_receipt_fields() -> None:
    now = datetime(2026, 12, 8, 10, 0, tzinfo=UTC)
    order_id = uuid.uuid4()
    event_id = uuid.uuid4()
    variant_id = uuid.uuid4()
    order_row = SimpleNamespace(
        id=order_id,
        order_number="AFFO-2026-0001",
        status="confirmed",
        payment_status="cod_pending",
        payment_method="cod",
        subtotal_minor=28000,
        discount_minor=0,
        delivery_fee_minor=0,
        tax_minor=0,
        total_minor=28000,
        wallet_applied_minor=0,
        amount_due_minor=28000,
        currency="INR",
        created_at=now,
        address_snapshot={
            "recipient_name": "Asha Rao",
            "phone": "9876543210",
            "line1": "12 MG Road",
            "locality": "Camp",
            "city": "Pune",
            "pincode": "411001",
        },
        status_events=[
            SimpleNamespace(
                id=event_id,
                from_status=None,
                to_status="confirmed",
                reason="Order placed",
                created_at=now,
            )
        ],
        items=[
            SimpleNamespace(
                variant_id=variant_id,
                name_snapshot="Shimla Apple",
                unit_snapshot="1 kg",
                sku_snapshot="SKU-APPL-1KG",
                quantity=2,
                unit_price_minor=14000,
                line_total_minor=28000,
                currency="INR",
            )
        ],
    )

    detail = _to_order_detail(order_row)
    assert detail.payment_method == "cod"
    assert detail.subtotal == Money(amount_minor=28000, currency="INR")
    assert detail.discount == Money(amount_minor=0, currency="INR")
    assert detail.delivery_fee == Money(amount_minor=0, currency="INR")
    assert detail.tax == Money(amount_minor=0, currency="INR")
    assert detail.wallet_applied == Money(amount_minor=0, currency="INR")
    assert detail.amount_due == Money(amount_minor=28000, currency="INR")
    assert detail.address_snapshot == {
        "recipient_name": "Asha Rao",
        "phone": "9876543210",
        "line1": "12 MG Road",
        "locality": "Camp",
        "city": "Pune",
        "pincode": "411001",
    }
    assert detail.items[0].unit == "1 kg"
    assert detail.items[0].sku == "SKU-APPL-1KG"
    assert detail.items[0].unit_price == Money(amount_minor=14000, currency="INR")
    assert len(detail.status_events) == 1
    assert detail.status_events[0].to_status == "confirmed"
