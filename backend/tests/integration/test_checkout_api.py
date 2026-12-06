"""Integration contract tests for cart, checkout quote, and order endpoints."""

import uuid
from collections.abc import AsyncIterator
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


class _FakeAsyncSession:
    async def run_sync(self, fn):
        return fn(object())

    async def commit(self) -> None:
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

    async def override_get_db() -> AsyncIterator[_FakeAsyncSession]:
        yield _FakeAsyncSession()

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

    async def fake_get_cart(_: object, __: object) -> CartResponse:
        return expected_cart

    async def fake_upsert(_: object, __: object, v_id: str, qty: int) -> CartResponse:
        assert v_id == variant_id
        assert qty == 2
        return expected_cart

    async def fake_remove(_: object, __: object, v_id: str) -> None:
        assert v_id == variant_id

    monkeypatch.setattr(cart_service, "get_cart", fake_get_cart)
    monkeypatch.setattr(cart_service, "upsert_cart_item", fake_upsert)
    monkeypatch.setattr(cart_service, "remove_cart_item", fake_remove)

    client = _client_with_auth()
    assert client.get("/api/v1/cart").json()["items"][0]["quantity"] == 2
    assert client.put(f"/api/v1/cart/items/{variant_id}", json={"quantity": 2}).status_code == 200
    assert client.put(f"/api/v1/cart/items/{variant_id}", json={"quantity": 0}).status_code == 422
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
    monkeypatch.setattr(orders_endpoint, "_run_create_order_sync", lambda *_, **__: order_detail)
    monkeypatch.setattr(
        orders_endpoint,
        "_run_cancel_order_sync",
        lambda *_, **__: order_detail.model_copy(update={"status": "cancelled"}),
    )

    async def fake_list_orders(_: object, __: uuid.UUID, **___: object):
        return [order_row], None

    async def fake_get_order(_: object, __: uuid.UUID, o_id: uuid.UUID):
        return order_row if o_id == order_id else None

    monkeypatch.setattr(orders_repo, "list_user_orders", fake_list_orders)
    monkeypatch.setattr(orders_repo, "get_user_order_by_id", fake_get_order)

    client = _client_with_auth()

    q_res = client.post("/api/v1/checkout/quote", json={"address_id": addr_id})
    assert q_res.status_code == 200
    assert q_res.json()["amount_due"] == {"amount_minor": 28000, "currency": "INR"}

    # Missing Idempotency-Key fails validation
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
    assert created.status_code == 200
    assert created.json()["payment_status"] == "cod_pending"

    listed = client.get("/api/v1/orders")
    assert listed.status_code == 200
    assert listed.json()["items"][0]["number"] == "AFFO-1001"

    fetched = client.get(f"/api/v1/orders/{order_id}")
    assert fetched.status_code == 200
    assert client.get(f"/api/v1/orders/{uuid.uuid4()}").status_code == 404

    cancelled = client.post(f"/api/v1/orders/{order_id}/cancel", json={"reason": "Changed mind"})
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
