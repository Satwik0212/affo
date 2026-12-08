"""Integration contract tests for admin endpoints and RBAC enforcement."""

import uuid
from collections.abc import Generator, Iterator
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_admin
from app.api.v1.endpoints import admin_inventory as admin_inv_ep
from app.api.v1.endpoints import admin_orders as admin_ord_ep
from app.core.config import get_settings
from app.db.session import get_db
from app.main import create_app
from app.repositories import customers as customers_repo
from app.repositories import orders as orders_repo
from app.repositories import reports as reports_repo
from app.schemas.admin import AdminReportSummary
from app.schemas.common import Money, PaginatedList
from app.schemas.inventory import AdminInventoryAdjustmentResponse, AdminInventoryItem
from app.schemas.order import OrderDetail, OrderLineItem
from app.services import inventory as inventory_service
from scripts.create_owner import ensure_owner_user
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


class _FakeSyncSession:
    def commit(self) -> None:
        return None

    def scalars(self, _):
        class _Res:
            def all(self):
                return []

        return _Res()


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

    def override_get_db() -> Iterator[_FakeSyncSession]:
        yield _FakeSyncSession()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


def test_customer_gets_403_on_all_admin_routes() -> None:
    prod_id = str(uuid.uuid4())
    order_id = str(uuid.uuid4())
    variant_id = str(uuid.uuid4())

    with _client_as(role="customer") as client:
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


def test_admin_products_list_and_detail_include_draft_and_inventory() -> None:
    now = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
    cat_id = uuid.UUID("11111111-1111-1111-1111-111111111111")
    prod_id = uuid.UUID("22222222-2222-2222-2222-222222222222")
    var_id = uuid.UUID("33333333-3333-3333-3333-333333333333")

    draft_product = SimpleNamespace(
        id=prod_id,
        slug="draft-mango",
        name="Draft Alphonso Mango",
        description="Seasonal draft",
        status="draft",
        is_featured=False,
        media_video_url=None,
        created_at=now,
        updated_at=now,
        category=SimpleNamespace(
            id=cat_id, name="Fruits", slug="fruits", parent_id=None
        ),
        media=[],
        variants=[
            SimpleNamespace(
                id=var_id,
                sku="SKU-MANG",
                label="1 kg",
                unit="1 kg",
                price_minor=25000,
                currency="INR",
                is_active=True,
                sort_order=0,
            )
        ],
    )
    balance = SimpleNamespace(variant_id=var_id, on_hand=15, reserved=3)

    class _FakeDb:
        def scalars(self, stmt):
            sql = str(stmt)
            if "inventory_balances" in sql:
                return [balance]

            class _Res:
                def all(self_inner):
                    return [draft_product]

            return _Res()

        def scalar(self, stmt):
            if stmt.compile().params.get("id_1") == prod_id:
                return draft_product
            return None

    def _override_db():
        yield _FakeDb()

    app = create_app()
    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[require_admin] = lambda: SimpleNamespace(
        id=uuid.uuid4(), role="admin", status="active"
    )

    with TestClient(app) as client:
        listed = client.get("/api/v1/admin/products")
        assert listed.status_code == 200
        body = listed.json()
        assert len(body["items"]) == 1
        item = body["items"][0]
        assert item["status"] == "draft"
        assert item["total_on_hand"] == 15
        assert item["total_reserved"] == 3
        assert item["variants"][0]["available"] is True

        detail = client.get(f"/api/v1/admin/products/{prod_id}")
        assert detail.status_code == 200
        assert detail.json()["id"] == str(prod_id)

        missing = client.get(f"/api/v1/admin/products/{uuid.uuid4()}")
        assert missing.status_code == 404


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

    monkeypatch.setattr(
        inventory_service,
        "list_admin_inventory",
        lambda *_, **__: PaginatedList(items=[inv_item], next_cursor=None, has_more=False),
    )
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
    monkeypatch.setattr(orders_repo, "list_admin_orders", lambda *_, **__: ([order_row], None))
    monkeypatch.setattr(orders_repo, "get_admin_order_by_id", lambda _, __: order_row)
    monkeypatch.setattr(
        customers_repo,
        "list_customers",
        lambda *_, **__: ([_sample_user(role="customer")], None),
    )
    monkeypatch.setattr(
        reports_repo,
        "get_summary_metrics",
        lambda *_, **__: AdminReportSummary(
            total_orders=5,
            total_revenue=Money(amount_minor=140000, currency="INR"),
            gross_revenue=Money(amount_minor=160000, currency="INR"),
            collected_revenue=Money(amount_minor=140000, currency="INR"),
            net_revenue=Money(amount_minor=140000, currency="INR"),
            pending_orders=2,
            active_products=12,
            total_customers=4,
        ),
    )
    monkeypatch.setattr(reports_repo, "count_orders_for_csv", lambda *_, **__: 1)
    monkeypatch.setattr(reports_repo, "iter_orders_for_csv", lambda *_, **__: iter([order_row]))

    with _client_as(role="admin") as client:
        assert client.get("/api/v1/admin/inventory").json()["items"][0]["on_hand"] == 20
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


@pytest.fixture(scope="module")
def _live_pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping live PostgreSQL admin auth tests."
        )

    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def _live_db_session(_live_pg_engine: Engine) -> Generator[Session, None, None]:
    with _live_pg_engine.connect() as connection:
        outer_tx = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer_tx.rollback()


def test_live_owner_provisioning_admin_login_and_rbac(_live_db_session: Session) -> None:
    owner_phone = f"+9199{uuid.uuid4().int % 100_000_000:08d}"
    owner_email = f"owner-{uuid.uuid4().hex[:8]}@example.com"
    owner_password = f"OwnerPass-{uuid.uuid4().hex[:8]}"

    owner, created = ensure_owner_user(
        _live_db_session,
        name="Farm Owner",
        phone=owner_phone,
        email=owner_email,
        password=owner_password,
    )
    assert created is True
    assert owner.role == "admin"
    assert owner.status == "active"

    # Re-running ensure_owner_user is idempotent.
    owner_again, created_again = ensure_owner_user(
        _live_db_session,
        name="Farm Owner",
        phone=owner_phone,
        email=owner_email,
        password=owner_password,
    )
    assert created_again is False
    assert owner_again.id == owner.id

    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield _live_db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        # 1. Unauthenticated access to protected admin routes returns 401.
        unauth_res = client.get("/api/v1/admin/reports/summary")
        assert unauth_res.status_code == 401
        assert unauth_res.json()["error"]["code"] == "unauthorized"

        # 2. Public registration creates a customer, never an admin, and gets 403 on admin routes.
        cust_phone = f"+9198{uuid.uuid4().int % 100_000_000:08d}"
        reg_res = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Customer User",
                "phone": cust_phone,
                "password": "CustomerPassword123",
            },
        )
        assert reg_res.status_code == 201
        assert reg_res.json()["role"] == "customer"

        cust_admin_res = client.get("/api/v1/admin/orders")
        assert cust_admin_res.status_code == 403
        assert cust_admin_res.json()["error"]["code"] == "forbidden"

        # 3. Admin login sets HttpOnly cookie, returns role="admin", and unlocks admin routes.
        login_res = client.post(
            "/api/v1/auth/login",
            json={"identifier": owner_email, "password": owner_password},
        )
        assert login_res.status_code == 200
        assert login_res.json()["role"] == "admin"
        assert "HttpOnly" in login_res.headers.get("set-cookie", "")

        summary_res = client.get("/api/v1/admin/reports/summary")
        assert summary_res.status_code == 200

        orders_res = client.get("/api/v1/admin/orders")
        assert orders_res.status_code == 200

        # 4. Logout revokes the admin session and restores 401 on admin routes.
        logout_res = client.post(
            "/api/v1/auth/logout",
            headers={"Origin": "http://localhost:5173"},
        )
        assert logout_res.status_code == 204
        assert client.get("/api/v1/admin/reports/summary").status_code == 401
