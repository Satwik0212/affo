"""Integration contract tests for cart, checkout quote, and order endpoints."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.api.v1.endpoints import checkout as checkout_endpoint
from app.api.v1.endpoints import orders as orders_endpoint
from app.db.session import get_db
from app.main import create_app
from app.repositories import orders as orders_repo
from app.schemas.cart import CartLine, CartResponse
from app.schemas.checkout import QuoteLineItem, QuoteResponse
from app.schemas.common import Money
from app.schemas.order import OrderDetail, OrderLineItem
from app.services import cart as cart_service


class _FakeSyncSession:
    def commit(self) -> None:
        return None


def _sample_user() -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
        name="Asha Rao",
        email="asha@example.com",
        phone="9876543210",
        role="customer",
        status="active",
        created_at=datetime(2026, 12, 1, 10, 0, tzinfo=UTC),
    )


def _client_with_auth() -> TestClient:
    app = create_app()
    user = _sample_user()

    def override_get_db() -> Iterator[_FakeSyncSession]:
        yield _FakeSyncSession()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


def test_cart_endpoints_enforce_positive_quantity_and_idempotency(monkeypatch) -> None:
    variant_id = "33333333-3333-3333-3333-333333333333"
    expected_cart = CartResponse(
        items=[
            CartLine(
                variant_id=variant_id,
                quantity=2,
                display_price=Money(amount_minor=14000, currency="INR"),
            )
        ]
    )

    def fake_upsert(_: object, __: object, v_id: str, qty: int) -> CartResponse:
        assert v_id == variant_id
        assert qty == 2
        return expected_cart

    def fake_remove(_: object, __: object, v_id: str) -> None:
        assert v_id == variant_id

    monkeypatch.setattr(cart_service, "get_cart", lambda _, __: expected_cart)
    monkeypatch.setattr(cart_service, "upsert_cart_item", fake_upsert)
    monkeypatch.setattr(cart_service, "remove_cart_item", fake_remove)

    with _client_with_auth() as client:
        assert client.get("/api/v1/cart").json()["items"][0]["quantity"] == 2
        assert (
            client.put(f"/api/v1/cart/items/{variant_id}", json={"quantity": 2}).status_code
            == 200
        )
        assert (
            client.put(f"/api/v1/cart/items/{variant_id}", json={"quantity": 0}).status_code
            == 422
        )
        assert client.delete(f"/api/v1/cart/items/{variant_id}").status_code == 204


def test_checkout_quote_and_orders_endpoints(monkeypatch) -> None:
    addr_id = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
    order_id = uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccccccc")
    variant_id = uuid.UUID("33333333-3333-3333-3333-333333333333")
    now = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)

    quote_res = QuoteResponse(
        quote_id="quote-1",
        expires_at=now,
        items=[
            QuoteLineItem(
                variant_id=str(variant_id),
                name="Shimla Apple - 1 kg",
                quantity=2,
                unit_price=Money(amount_minor=14000, currency="INR"),
                line_total=Money(amount_minor=28000, currency="INR"),
            )
        ],
        subtotal=Money(amount_minor=28000, currency="INR"),
        discount=Money(amount_minor=0, currency="INR"),
        delivery_fee=Money(amount_minor=0, currency="INR"),
        tax=Money(amount_minor=0, currency="INR"),
        total=Money(amount_minor=28000, currency="INR"),
        wallet_applied=Money(amount_minor=0, currency="INR"),
        amount_due=Money(amount_minor=28000, currency="INR"),
        issues=[],
    )
    order_detail = OrderDetail(
        id=str(order_id),
        number="AFFO-1001",
        status="confirmed",
        payment_status="cod_pending",
        total=Money(amount_minor=28000, currency="INR"),
        created_at=now,
        items=[
            OrderLineItem(
                variant_id=str(variant_id),
                name="Shimla Apple - 1 kg",
                quantity=2,
                unit_price=Money(amount_minor=14000, currency="INR"),
                line_total=Money(amount_minor=28000, currency="INR"),
            )
        ],
    )
    order_row = SimpleNamespace(
        id=order_id,
        order_number="AFFO-1001",
        status="confirmed",
        payment_status="cod_pending",
        total_minor=28000,
        currency="INR",
        created_at=now,
        items=[
            SimpleNamespace(
                variant_id=variant_id,
                name_snapshot="Shimla Apple - 1 kg",
                quantity=2,
                unit_price_minor=14000,
                line_total_minor=28000,
                currency="INR",
            )
        ],
    )

    monkeypatch.setattr(checkout_endpoint, "_run_quote_sync", lambda *_, **__: quote_res)
    monkeypatch.setattr(
        orders_endpoint,
        "_run_create_order_sync",
        lambda *_, **__: (201, order_detail),
    )
    monkeypatch.setattr(
        orders_endpoint,
        "_run_cancel_order_sync",
        lambda *_, **__: order_detail.model_copy(update={"status": "cancelled"}),
    )
    monkeypatch.setattr(orders_repo, "list_user_orders", lambda *_, **__: ([order_row], None))
    monkeypatch.setattr(
        orders_repo,
        "get_user_order_by_id",
        lambda _, __, o_id: order_row if o_id == order_id else None,
    )

    with _client_with_auth() as client:
        q_res = client.post("/api/v1/checkout/quote", json={"address_id": addr_id})
        assert q_res.status_code == 200
        assert q_res.json()["amount_due"] == {"amount_minor": 28000, "currency": "INR"}

        no_key = client.post(
            "/api/v1/orders",
            json={"address_id": addr_id, "payment_method": "cod"},
        )
        assert no_key.status_code == 422

        created = client.post(
            "/api/v1/orders",
            json={"address_id": addr_id, "payment_method": "cod"},
            headers={"Idempotency-Key": "idem-order-1"},
        )
        assert created.status_code == 201
        assert created.json()["payment_status"] == "cod_pending"

        listed = client.get("/api/v1/orders")
        assert listed.status_code == 200
        assert listed.json()["items"][0]["number"] == "AFFO-1001"

        fetched = client.get(f"/api/v1/orders/{order_id}")
        assert fetched.status_code == 200
        assert client.get(f"/api/v1/orders/{uuid.uuid4()}").status_code == 404

        cancelled = client.post(
            f"/api/v1/orders/{order_id}/cancel",
            json={"reason": "Changed mind"},
        )
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"

        bad_payment = client.post(
            "/api/v1/orders",
            json={"address_id": addr_id, "payment_method": "upi"},
            headers={"Idempotency-Key": "idem-order-bad-pm"},
        )
        assert bad_payment.status_code == 422


def test_order_rejects_unsupported_slot_coupon_wallet_fields(monkeypatch) -> None:
    addr_id = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
    with _client_with_auth() as client:
        for field, val in [
            ("slot_id", "slot-1"),
            ("coupon_code", "ANNA10"),
            ("wallet_amount_minor", 500),
        ]:
            res = client.post(
                "/api/v1/orders",
                json={"address_id": addr_id, "payment_method": "cod", field: val},
                headers={"Idempotency-Key": f"idem-{field}"},
            )
            assert res.status_code == 422
            assert res.json()["error"]["code"] == "validation_error"


def test_cart_quantity_max_99_and_50_line_limit(monkeypatch) -> None:
    from app.repositories import carts as carts_repo

    variant_ids = [uuid.uuid4() for _ in range(51)]
    existing_items = [
        SimpleNamespace(variant_id=vid, quantity=1, variant=None)
        for vid in variant_ids[:50]
    ]
    fake_cart = SimpleNamespace(id=uuid.uuid4(), items=existing_items)

    monkeypatch.setattr(
        carts_repo,
        "get_active_variant",
        lambda *_: SimpleNamespace(id=variant_ids[50]),
    )
    monkeypatch.setattr(carts_repo, "get_or_create_cart", lambda *_: fake_cart)
    monkeypatch.setattr(carts_repo, "upsert_cart_item", lambda *_: None)
    monkeypatch.setattr(carts_repo, "get_cart_with_items", lambda *_: fake_cart)

    with _client_with_auth() as client:
        over_max = client.put(f"/api/v1/cart/items/{variant_ids[0]}", json={"quantity": 100})
        assert over_max.status_code == 422

        # Updating existing line in a 50-line cart is allowed
        ok_existing = client.put(f"/api/v1/cart/items/{variant_ids[0]}", json={"quantity": 2})
        assert ok_existing.status_code == 200

        # Adding 51st distinct line is rejected with 422
        over_lines = client.put(f"/api/v1/cart/items/{variant_ids[50]}", json={"quantity": 1})
        assert over_lines.status_code == 422
        assert over_lines.json()["error"]["code"] == "validation_error"


def test_integrity_error_handler_returns_409_without_leaking_sql(monkeypatch) -> None:
    from sqlalchemy.exc import IntegrityError

    def raise_integrity(*_, **__):
        raise IntegrityError(
            "INSERT INTO orders ...",
            {},
            Exception("duplicate key value violates unique constraint uq_orders"),
        )

    monkeypatch.setattr(orders_endpoint, "_run_create_order_sync", raise_integrity)
    addr_id = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
    with _client_with_auth() as client:
        res = client.post(
            "/api/v1/orders",
            json={"address_id": addr_id, "payment_method": "cod"},
            headers={"Idempotency-Key": "idem-integrity"},
        )
        assert res.status_code == 409
        body = res.json()
        assert body["error"]["code"] == "conflict"
        assert "uq_orders" not in body["error"]["message"]
        assert "INSERT" not in body["error"]["message"]


def test_order_detail_exposes_totals_address_snapshot_and_status_events() -> None:
    now = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
    order_id = uuid.uuid4()
    event_id = uuid.uuid4()
    variant_id = uuid.uuid4()
    order_row = SimpleNamespace(
        id=order_id,
        order_number="AFFO-2002",
        status="confirmed",
        payment_status="cod_pending",
        total_minor=28000,
        subtotal_minor=28000,
        discount_minor=0,
        delivery_fee_minor=0,
        tax_minor=0,
        wallet_applied_minor=0,
        amount_due_minor=28000,
        currency="INR",
        created_at=now,
        address_snapshot={"city": "Pune", "pincode": "411001"},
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
                name_snapshot="Shimla Apple - 1 kg",
                quantity=2,
                unit_price_minor=14000,
                line_total_minor=28000,
                currency="INR",
            )
        ],
    )
    detail = orders_endpoint._to_order_detail(order_row)
    assert detail.subtotal == Money(amount_minor=28000, currency="INR")
    assert detail.amount_due == Money(amount_minor=28000, currency="INR")
    assert detail.address_snapshot == {"city": "Pune", "pincode": "411001"}
    assert len(detail.status_events) == 1
    assert detail.status_events[0].to_status == "confirmed"
