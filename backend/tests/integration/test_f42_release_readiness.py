"""End-to-end live PostgreSQL HTTP release acceptance tests for F42."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from typing import Any

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.db.session import get_db
from app.main import create_app
from app.models import Category, InventoryBalance, Product, ProductVariant
from scripts.create_owner import ensure_owner_user
from scripts.release_smoke_check import verify_single_alembic_head
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target

CSRF_HEADERS = {"Origin": "http://localhost:5173"}


@pytest.fixture(scope="module")
def _f42_pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured; skipping live F42 release tests.")

    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url, pool_pre_ping=True)
    try:
        yield engine
    finally:
        engine.dispose()


def _truncate_tables(engine: Engine) -> None:
    with engine.begin() as conn:
        tables = list(
            conn.execute(
                text(
                    """
                    SELECT tablename
                    FROM pg_tables
                    WHERE schemaname = 'public'
                      AND tablename <> 'alembic_version'
                    """
                )
            ).scalars()
        )
        if tables:
            joined = ", ".join(f'"{t}"' for t in tables)
            conn.execute(text(f"TRUNCATE TABLE {joined} RESTART IDENTITY CASCADE"))


@pytest.fixture()
def f42_client(_f42_pg_engine: Engine) -> Generator[tuple[TestClient, Any], None, None]:
    _truncate_tables(_f42_pg_engine)
    rate_limiter.clear()

    session_factory = sessionmaker(
        bind=_f42_pg_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
    app = create_app()

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, session_factory
    finally:
        rate_limiter.clear()
        _truncate_tables(_f42_pg_engine)


def test_f42_live_release_acceptance_end_to_end(
    f42_client: tuple[TestClient, Any],
) -> None:
    client, session_factory = f42_client

    # 1. Single Alembic head invariant
    assert verify_single_alembic_head() == "0011_variant_compare_at_price"

    # 2. Health, readiness, security headers, and request_id
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "mode": "api"}
    assert health.headers.get("X-Request-Id")
    assert health.headers.get("X-Content-Type-Options") == "nosniff"

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200

    # 3. Seed owner and active catalogue variant directly in PostgreSQL
    owner_phone = "+919900004200"
    owner_password = f"OwnerF42-{uuid.uuid4().hex[:8]}"
    with session_factory() as db:
        ensure_owner_user(
            db,
            name="F42 Release Owner",
            phone=owner_phone,
            email="f42-owner@example.com",
            password=owner_password,
        )
        from sqlalchemy import select

        from app.models.serviceability import ServiceablePincode

        if (
            db.scalar(select(ServiceablePincode).where(ServiceablePincode.pincode == "560034"))
            is None
        ):
            db.add(
                ServiceablePincode(
                    pincode="560034",
                    city="Bengaluru",
                    state="Karnataka",
                    is_active=True,
                    min_order_minor=0,
                    delivery_fee_minor=0,
                )
            )
        cat = Category(name="F42 Produce", slug="f42-produce", is_active=True)
        db.add(cat)
        db.flush()

        prod = Product(
            category_id=cat.id,
            name="F42 Organic Honey",
            slug="f42-organic-honey",
            status="active",
        )
        db.add(prod)
        db.flush()

        var = ProductVariant(
            product_id=prod.id,
            sku="F42-HONEY-500G",
            label="500 g",
            unit="500 g",
            price_minor=25000,
            is_active=True,
        )
        db.add(var)
        db.flush()

        db.add(InventoryBalance(variant_id=var.id, on_hand=10, reserved=0))
        db.commit()
        product_id = str(prod.id)
        variant_id = str(var.id)

    # 4. Catalogue public endpoints
    cat_ids = {item["id"] for item in client.get("/api/v1/categories").json()["items"]}
    assert str(cat.id) in cat_ids
    prod_ids = {item["id"] for item in client.get("/api/v1/products").json()["items"]}
    assert product_id in prod_ids
    assert client.get(f"/api/v1/products/{product_id}").status_code == 200
    missing_prod = client.get(f"/api/v1/products/{uuid.uuid4()}")
    assert missing_prod.status_code == 404
    assert missing_prod.json()["error"]["code"] == "not_found"

    # 5. Customer registration, address, cart, quote, order creation, detail, and cancellation
    cust_phone = "9800004201"
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "F42 Buyer", "phone": cust_phone, "password": "BuyerPassword123"},
        headers={"X-Forwarded-For": "198.51.100.201"},
    )
    assert reg.status_code == 201

    # Customer cannot access admin routes (403 envelope)
    forbidden = client.get("/api/v1/admin/orders")
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "forbidden"

    addr = client.post(
        "/api/v1/addresses",
        json={
            "recipient_name": "F42 Buyer",
            "phone": "+919800004201",
            "line1": "42 Farm Way",
            "locality": "Koramangala",
            "city": "Bengaluru",
            "pincode": "560034",
            "is_default": True,
        },
        headers=CSRF_HEADERS,
    )
    assert addr.status_code == 201
    address_id = addr.json()["id"]

    cart_put = client.put(
        f"/api/v1/cart/items/{variant_id}",
        json={"quantity": 2},
        headers=CSRF_HEADERS,
    )
    assert cart_put.status_code == 200

    quote = client.post(
        "/api/v1/checkout/quote",
        json={"address_id": address_id},
        headers=CSRF_HEADERS,
    )
    assert quote.status_code == 200
    assert quote.json()["total"]["amount_minor"] == 50000

    order1 = client.post(
        "/api/v1/orders",
        json={"address_id": address_id, "payment_method": "cod"},
        headers={**CSRF_HEADERS, "Idempotency-Key": "f42-order-1"},
    )
    assert order1.status_code == 201
    order1_id = order1.json()["id"]
    assert client.get(f"/api/v1/orders/{order1_id}").status_code == 200

    cancel = client.post(
        f"/api/v1/orders/{order1_id}/cancel",
        json={"reason": "Customer changed mind"},
        headers=CSRF_HEADERS,
    )
    assert cancel.status_code == 200
    assert cancel.json()["status"] == "cancelled"

    # Place second COD order for admin COD capture + duplicate capture refusal
    assert (
        client.put(
            f"/api/v1/cart/items/{variant_id}",
            json={"quantity": 1},
            headers=CSRF_HEADERS,
        ).status_code
        == 200
    )
    order2 = client.post(
        "/api/v1/orders",
        json={"address_id": address_id, "payment_method": "cod"},
        headers={**CSRF_HEADERS, "Idempotency-Key": "f42-order-2"},
    )
    assert order2.status_code == 201
    order2_id = order2.json()["id"]

    # Logout customer -> /me returns 401
    assert client.post("/api/v1/auth/logout", headers=CSRF_HEADERS).status_code == 204
    assert client.get("/api/v1/me").status_code == 401

    # 6. Admin login, COD capture, COD capture refusal on cancelled order, audit & notifications
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": owner_phone, "password": owner_password},
        headers={"X-Forwarded-For": "198.51.100.202"},
    )
    assert admin_login.status_code == 200
    assert admin_login.json()["role"] == "admin"

    cod_ok = client.post(
        f"/api/v1/admin/orders/{order2_id}/cod-capture",
        headers=CSRF_HEADERS,
    )
    assert cod_ok.status_code == 200
    assert cod_ok.json()["payment_status"] == "captured"

    # Cancelled order COD capture refused (409)
    cod_refused = client.post(
        f"/api/v1/admin/orders/{order1_id}/cod-capture",
        headers=CSRF_HEADERS,
    )
    assert cod_refused.status_code == 409
    assert cod_refused.json()["error"]["code"] == "invalid_state_transition"

    # Admin notification + audit event endpoints
    notif = client.post(
        "/api/v1/admin/notifications",
        json={"title": "F42 Smoke", "body": "Release smoke check"},
        headers=CSRF_HEADERS,
    )
    assert notif.status_code == 201
    notif_id = notif.json()["id"]
    assert client.get("/api/v1/admin/notifications").json()["unread_count"] == 1
    assert (
        client.post(
            f"/api/v1/admin/notifications/{notif_id}/read",
            headers=CSRF_HEADERS,
        ).status_code
        == 200
    )
    assert client.get("/api/v1/admin/audit-events").status_code == 200
