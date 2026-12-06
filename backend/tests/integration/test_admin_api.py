"""Integration contract tests for admin endpoints and RBAC enforcement."""

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.api.v1.endpoints import admin_inventory as admin_inv_ep
from app.api.v1.endpoints import admin_orders as admin_ord_ep
from app.db.session import get_db
from app.main import create_app
from app.repositories import customers as customers_repo
from app.repositories import orders as orders_repo
from app.repositories import reports as reports_repo
from app.schemas.admin import AdminReportSummary
from app.schemas.common import Money
from app.schemas.inventory import AdminInventoryAdjustmentResponse, AdminInventoryItem
from app.schemas.order import OrderDetail, OrderLineItem
from app.services import inventory as inventory_service


class _FakeAsyncSession:
    async def run_sync(self, fn):
        return fn(object())

    async def commit(self) -> None:
        return None


def _sample_user(*, role: str) -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
        name="Admin User" if role == "admin" else "Customer User",
        email=f"{role}@example.com",
        phone="9876543210",
        role=role,
        status="active",
        created_at=datetime(2026, 12, 1, 10, 0, tzinfo=UTC),
    )


def _client_as(*, role: str) -> TestClient:
    app = create_app()
    user = _sample_user(role=role)

    async def override_get_db() -> AsyncIterator[_FakeAsyncSession]:
        yield _FakeAsyncSession()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


def test_customer_gets_403_on_all_admin_routes() -> None:
    client = _client_as(role="customer")
    prod_id = str(uuid.uuid4())
    order_id = str(uuid.uuid4())
    variant_id = str(uuid.uuid4())

    admin_requests = [
        client.post(
            "/api/v1/admin/products",
            json={
                "name": "Tomato",
                "description": "Fresh",
                "category_id": str(uuid.uuid4()),
                "unit": "1 kg",
                "price_minor": 5000,
                "is_active": True,
            },
        ),
        client.patch(f"/api/v1/admin/products/{prod_id}", json={"name": "Tomatoes"}),
        client.get("/api/v1/admin/inventory"),
        client.post(
            "/api/v1/admin/inventory/adjustments",
            json={"variant_id": variant_id, "delta": 5, "reason": "Restock"},
        ),
        client.get("/api/v1/admin/orders"),
        client.get(f"/api/v1/admin/orders/{order_id}"),
        client.patch(f"/api/v1/admin/orders/{order_id}/status", json={"status": "packed"}),
        client.post(f"/api/v1/admin/orders/{order_id}/cod-capture"),
        client.get("/api/v1/admin/customers"),
        client.get("/api/v1/admin/reports/summary"),
        client.get("/api/v1/admin/reports/orders.csv"),
    ]

    for res in admin_requests:
        assert res.status_code == 403
        assert res.json()["error"]["code"] == "forbidden"


def test_admin_inventory_orders_customers_and_reports(monkeypatch) -> None:
    variant_id = uuid.UUID("33333333-3333-3333-3333-333333333333")
    product_id = uuid.UUID("22222222-2222-2222-2222-222222222222")
    order_id = uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccccccc")
    now = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)

    inv_item = AdminInventoryItem(
        variant_id=str(variant_id),
        product_id=str(product_id),
        product_name="Shimla Apple",
        sku="SKU-APPL",
        unit="1 kg",
        on_hand=20,
        reserved=2,
    )
    adj_res = AdminInventoryAdjustmentResponse(
        movement_id="mov-1",
        variant_id=str(variant_id),
        on_hand=25,
        reserved=2,
    )
    order_detail = OrderDetail(
        id=str(order_id),
        number="AFFO-1001",
        status="packed",
        payment_status="captured",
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
        items=[],
    )

    async def fake_list_inv(_: object) -> list[AdminInventoryItem]:
        return [inv_item]

    monkeypatch.setattr(inventory_service, "list_admin_inventory", fake_list_inv)
    monkeypatch.setattr(
        admin_inv_ep.inventory_service,
        "adjust_inventory",
        lambda *_, **__: adj_res,
    )
    monkeypatch.setattr(
        admin_ord_ep,
        "_run_status_transition_sync",
        lambda *_, **__: order_detail,
    )
    monkeypatch.setattr(
        admin_ord_ep,
        "_run_cod_capture_sync",
        lambda *_, **__: order_detail,
    )

    async def fake_list_admin_orders(_: object, **__: object):
        return [order_row], None

    async def fake_get_admin_order(_: object, __: uuid.UUID):
        return order_row

    async def fake_list_customers(_: object, **__: object):
        return [_sample_user(role="customer")], None

    async def fake_summary(_: object) -> AdminReportSummary:
        return AdminReportSummary(
            total_orders=5,
            total_revenue=Money(amount_minor=140000, currency="INR"),
            pending_orders=2,
            active_products=12,
            total_customers=4,
        )

    async def fake_csv_orders(_: object):
        return [order_row]

    monkeypatch.setattr(orders_repo, "list_admin_orders", fake_list_admin_orders)
    monkeypatch.setattr(orders_repo, "get_admin_order_by_id", fake_get_admin_order)
    monkeypatch.setattr(customers_repo, "list_customers", fake_list_customers)
    monkeypatch.setattr(reports_repo, "get_summary_metrics", fake_summary)
    monkeypatch.setattr(reports_repo, "list_orders_for_csv", fake_csv_orders)

    client = _client_as(role="admin")

    assert client.get("/api/v1/admin/inventory").json()[0]["on_hand"] == 20
    assert (
        client.post(
            "/api/v1/admin/inventory/adjustments",
            json={"variant_id": str(variant_id), "delta": 5, "reason": "Restock"},
        ).json()["on_hand"]
        == 25
    )
    assert client.get("/api/v1/admin/orders").json()["items"][0]["number"] == "AFFO-1001"
    assert client.get(f"/api/v1/admin/orders/{order_id}").status_code == 200
    assert (
        client.patch(
            f"/api/v1/admin/orders/{order_id}/status",
            json={"status": "packed"},
        ).json()["status"]
        == "packed"
    )
    assert (
        client.post(f"/api/v1/admin/orders/{order_id}/cod-capture").json()["payment_status"]
        == "captured"
    )
    assert client.get("/api/v1/admin/customers").json()["items"][0]["phone"] == "9876543210"
    assert client.get("/api/v1/admin/reports/summary").json()["total_orders"] == 5

    csv_res = client.get("/api/v1/admin/reports/orders.csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "AFFO-1001" in csv_res.text
