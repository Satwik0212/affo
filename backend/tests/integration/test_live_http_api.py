"""Live FastAPI HTTP integration tests against the configured PostgreSQL test database."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models import Category, InventoryBalance, Product, ProductVariant, User
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target

CSRF_HEADERS = {"Origin": "http://localhost:5173"}


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    """Ensure the isolated test database is at Alembic head and yield an engine."""
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping live HTTP integration tests."
        )

    assert_distinct_test_database_target(test_db_url, settings.database_url)

    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url, pool_pre_ping=True)
    try:
        yield engine
    finally:
        engine.dispose()


def _truncate_all_tables(pg_engine: Engine) -> None:
    """Truncate all application tables except alembic_version."""
    with pg_engine.begin() as conn:
        rows = conn.execute(
            text(
                """
                SELECT tablename
                FROM pg_tables
                WHERE schemaname = 'public'
                  AND tablename <> 'alembic_version'
                """
            )
        ).scalars()
        tables = list(rows)
        if tables:
            joined = ", ".join(f'"{t}"' for t in tables)
            conn.execute(text(f"TRUNCATE TABLE {joined} RESTART IDENTITY CASCADE"))


@pytest.fixture()
def clean_db(pg_engine: Engine) -> Generator[None, None, None]:
    """Truncate all application tables before and after each test for clean isolation."""
    _truncate_all_tables(pg_engine)
    yield
    _truncate_all_tables(pg_engine)


@pytest.fixture()
def live_client(pg_engine: Engine, clean_db: None) -> Generator[TestClient, None, None]:
    """Yield a FastAPI TestClient wired to the real PostgreSQL test database."""
    app = create_app()
    session_factory = sessionmaker(
        bind=pg_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client


def _seed_catalogue_item(
    pg_engine: Engine,
    *,
    stock_on_hand: int = 10,
    price_minor: int = 7500,
) -> tuple[str, str, str]:
    """Seed an active category, product, variant, and inventory level in PostgreSQL."""
    from app.models.serviceability import ServiceablePincode

    with Session(pg_engine) as session:
        for pin, city, state in (
            ("560001", "Bengaluru", "Karnataka"),
            ("700016", "Kolkata", "West Bengal"),
            ("411001", "Pune", "Maharashtra"),
        ):
            if (
                session.scalar(
                    select(ServiceablePincode).where(ServiceablePincode.pincode == pin)
                )
                is None
            ):
                session.add(
                    ServiceablePincode(
                        pincode=pin,
                        city=city,
                        state=state,
                        is_active=True,
                        min_order_minor=0,
                        delivery_fee_minor=0,
                    )
                )
        category = Category(
            name="Ghee & Oils",
            slug=f"ghee-oils-{uuid.uuid4().hex[:6]}",
            sort_order=1,
            is_active=True,
        )
        session.add(category)
        session.flush()

        product = Product(
            category_id=category.id,
            name="A2 Cow Ghee",
            slug=f"a2-cow-ghee-{uuid.uuid4().hex[:6]}",
            description="Pure bilona A2 cow ghee",
            status="active",
            is_featured=True,
        )
        session.add(product)
        session.flush()

        variant = ProductVariant(
            product_id=product.id,
            sku=f"GHEE-{uuid.uuid4().hex[:6].upper()}",
            label="500 ml",
            unit="500ml",
            price_minor=price_minor,
            currency="INR",
            is_active=True,
            sort_order=1,
        )
        session.add(variant)
        session.flush()

        inventory = InventoryBalance(
            variant_id=variant.id,
            on_hand=stock_on_hand,
            reserved=0,
        )
        session.add(inventory)
        session.commit()
        return str(category.id), str(product.id), str(variant.id)


def _create_admin_user(pg_engine: Engine, *, email: str = "admin@example.com") -> str:
    """Insert an active admin user directly in PostgreSQL and return its email."""
    with Session(pg_engine) as session:
        admin = User(
            name="Admin User",
            email=email,
            phone="9999999999",
            password_hash=hash_password("AdminPass123!"),
            role="admin",
            status="active",
        )
        session.add(admin)
        session.commit()
        return admin.email


def _assert_error_envelope(
    response,
    *,
    expected_status: int,
    expected_code: str | None = None,
) -> dict:
    """Assert standard error envelope structure."""
    assert response.status_code == expected_status
    body = response.json()
    assert "error" in body
    err = body["error"]
    assert "code" in err
    assert "message" in err
    assert "request_id" in err
    if expected_code is not None:
        assert err["code"] == expected_code
    return err


def test_live_auth_register_login_session_and_duplicate_conflict(live_client: TestClient) -> None:
    """Verify registration, authenticated session, logout, login, and 409 duplicate handling."""
    reg_res = live_client.post(
        "/api/v1/auth/register",
        json={
            "name": "Asha Rao",
            "email": "asha@example.com",
            "phone": "9876543210",
            "password": "strongpassword123",
        },
    )
    assert reg_res.status_code == 201
    assert reg_res.json()["email"] == "asha@example.com"
    assert "HttpOnly" in reg_res.headers.get("set-cookie", "")

    me_res = live_client.get("/api/v1/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "asha@example.com"

    logout_res = live_client.post("/api/v1/auth/logout", headers=CSRF_HEADERS)
    assert logout_res.status_code == 204
    assert live_client.get("/api/v1/me").status_code == 401

    login_res = live_client.post(
        "/api/v1/auth/login",
        json={"identifier": "asha@example.com", "password": "strongpassword123"},
    )
    assert login_res.status_code == 200
    assert live_client.get("/api/v1/me").status_code == 200

    dup_res = live_client.post(
        "/api/v1/auth/register",
        json={
            "name": "Asha Duplicate",
            "email": "asha@example.com",
            "phone": "9876543211",
            "password": "strongpassword123",
        },
    )
    _assert_error_envelope(dup_res, expected_status=409)


def test_live_catalogue_reads_and_404_envelope(
    live_client: TestClient,
    pg_engine: Engine,
) -> None:
    """Verify live catalogue category/product reads and 404 error envelope."""
    _, product_id, _ = _seed_catalogue_item(pg_engine)

    cat_res = live_client.get("/api/v1/categories")
    assert cat_res.status_code == 200
    assert len(cat_res.json()["items"]) == 1

    prod_res = live_client.get("/api/v1/products")
    assert prod_res.status_code == 200
    assert len(prod_res.json()["items"]) == 1

    detail_res = live_client.get(f"/api/v1/products/{product_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == product_id

    missing_res = live_client.get(f"/api/v1/products/{uuid.uuid4()}")
    _assert_error_envelope(missing_res, expected_status=404)


def test_live_cart_quote_cod_order_idempotency_and_cancellation(
    live_client: TestClient,
    pg_engine: Engine,
) -> None:
    """Verify E2E cart -> quote -> COD order -> idempotency replay -> cancel -> release."""
    _, _, variant_id = _seed_catalogue_item(pg_engine, stock_on_hand=5, price_minor=12000)

    # Register & authenticate
    reg_res = live_client.post(
        "/api/v1/auth/register",
        json={
            "name": "Ravi Kumar",
            "email": "ravi@example.com",
            "phone": "9876501234",
            "password": "strongpassword123",
        },
    )
    assert reg_res.status_code == 201

    # Add address
    addr_res = live_client.post(
        "/api/v1/addresses",
        headers=CSRF_HEADERS,
        json={
            "recipient_name": "Ravi Kumar",
            "phone": "9876501234",
            "line1": "12 MG Road",
            "locality": "Indiranagar",
            "city": "Bengaluru",
            "pincode": "560001",
            "is_default": True,
        },
    )
    assert addr_res.status_code == 201
    address_id = addr_res.json()["id"]

    # Cart add, update, 422 on 0 qty, remove, re-add
    add_res = live_client.put(
        f"/api/v1/cart/items/{variant_id}",
        headers=CSRF_HEADERS,
        json={"quantity": 1},
    )
    assert add_res.status_code == 200
    cart_res = live_client.get("/api/v1/cart")
    assert cart_res.status_code == 200
    assert cart_res.json()["items"][0]["quantity"] == 1

    upd_res = live_client.put(
        f"/api/v1/cart/items/{variant_id}",
        headers=CSRF_HEADERS,
        json={"quantity": 2},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["items"][0]["quantity"] == 2

    invalid_qty = live_client.put(
        f"/api/v1/cart/items/{variant_id}",
        headers=CSRF_HEADERS,
        json={"quantity": 0},
    )
    _assert_error_envelope(invalid_qty, expected_status=422)

    del_res = live_client.delete(f"/api/v1/cart/items/{variant_id}", headers=CSRF_HEADERS)
    assert del_res.status_code == 204
    assert live_client.get("/api/v1/cart").json()["items"] == []

    # Re-add 2 units for checkout
    readd_res = live_client.put(
        f"/api/v1/cart/items/{variant_id}",
        headers=CSRF_HEADERS,
        json={"quantity": 2},
    )
    assert readd_res.status_code == 200

    # Quote
    quote_res = live_client.post(
        "/api/v1/checkout/quote",
        headers=CSRF_HEADERS,
        json={"address_id": address_id},
    )
    assert quote_res.status_code == 200
    quote_id = quote_res.json()["quote_id"]

    # Invalid payment method -> 422
    bad_pm = live_client.post(
        "/api/v1/orders",
        headers={**CSRF_HEADERS, "Idempotency-Key": "idem-bad-pm"},
        json={"quote_id": quote_id, "address_id": address_id, "payment_method": "crypto"},
    )
    _assert_error_envelope(bad_pm, expected_status=422)

    # COD order creation
    idem_key = f"idem-cod-{uuid.uuid4().hex[:8]}"
    order_payload = {"quote_id": quote_id, "address_id": address_id, "payment_method": "cod"}
    order_res = live_client.post(
        "/api/v1/orders",
        headers={**CSRF_HEADERS, "Idempotency-Key": idem_key},
        json=order_payload,
    )
    assert order_res.status_code == 201
    order_id = order_res.json()["id"]
    assert order_res.json()["status"] == "confirmed"

    # Inventory reserved
    with Session(pg_engine) as session:
        inv = session.execute(
            select(InventoryBalance).where(InventoryBalance.variant_id == uuid.UUID(variant_id))
        ).scalar_one()
        assert inv.reserved == 2

    # Idempotency replay
    replay_res = live_client.post(
        "/api/v1/orders",
        headers={**CSRF_HEADERS, "Idempotency-Key": idem_key},
        json=order_payload,
    )
    assert replay_res.status_code in (200, 201)
    assert replay_res.json()["id"] == order_id

    # Idempotency conflict with different payload
    conflict_res = live_client.post(
        "/api/v1/orders",
        headers={**CSRF_HEADERS, "Idempotency-Key": idem_key},
        json={
            "quote_id": str(uuid.uuid4()),
            "address_id": address_id,
            "payment_method": "cod",
        },
    )
    _assert_error_envelope(conflict_res, expected_status=409)

    # Order cancellation releases inventory
    cancel_res = live_client.post(f"/api/v1/orders/{order_id}/cancel", headers=CSRF_HEADERS)
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"

    with Session(pg_engine) as session:
        inv = session.execute(
            select(InventoryBalance).where(InventoryBalance.variant_id == uuid.UUID(variant_id))
        ).scalar_one()
        assert inv.reserved == 0


def test_live_admin_authorization_403_and_admin_access(
    live_client: TestClient,
    pg_engine: Engine,
) -> None:
    """Verify customer receives 403 on admin endpoints while admin succeeds."""
    live_client.post(
        "/api/v1/auth/register",
        json={
            "name": "Regular Customer",
            "email": "cust@example.com",
            "phone": "9876540001",
            "password": "strongpassword123",
        },
    )
    forbidden_res = live_client.get("/api/v1/admin/orders")
    _assert_error_envelope(forbidden_res, expected_status=403)

    admin_email = _create_admin_user(pg_engine)
    live_client.post("/api/v1/auth/logout", headers=CSRF_HEADERS)
    login_res = live_client.post(
        "/api/v1/auth/login",
        json={"identifier": admin_email, "password": "AdminPass123!"},
    )
    assert login_res.status_code == 200
    assert live_client.get("/api/v1/admin/orders").status_code == 200


def test_live_cart_concurrency_and_reservation_expiry(
    pg_engine: Engine,
    clean_db: None,
) -> None:
    """Verify concurrent cart upserts succeed and expired quotes do not allow checkout."""
    _, _, variant_id = _seed_catalogue_item(pg_engine, stock_on_hand=3, price_minor=5000)

    app = create_app()
    session_factory = sessionmaker(
        bind=pg_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Concurrent User",
                "email": "conc@example.com",
                "phone": "9876540099",
                "password": "strongpassword123",
            },
        )
        assert reg.status_code == 201
        cookies = dict(client.cookies)

        def _upsert(qty: int) -> int:
            with TestClient(app) as c:
                c.cookies.update(cookies)
                r = c.put(
                    f"/api/v1/cart/items/{variant_id}",
                    headers=CSRF_HEADERS,
                    json={"quantity": qty},
                )
                return r.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(_upsert, [1, 2]))
        assert all(code == 200 for code in statuses)

        addr_res = client.post(
            "/api/v1/addresses",
            headers=CSRF_HEADERS,
            json={
                "recipient_name": "Concurrent User",
                "phone": "9876540099",
                "line1": "101 Park St",
                "locality": "Park Street",
                "city": "Kolkata",
                "pincode": "700016",
                "is_default": True,
            },
        )
        assert addr_res.status_code == 201
        address_id = addr_res.json()["id"]
        quote_res = client.post(
            "/api/v1/checkout/quote",
            headers=CSRF_HEADERS,
            json={"address_id": address_id},
        )
        assert quote_res.status_code == 200
        quote_id = quote_res.json()["quote_id"]

        # Expire the quote in DB and verify order creation rejects expired quote
        with Session(pg_engine) as session:
            session.execute(
                text("UPDATE checkout_quotes SET expires_at = :past WHERE id = :qid"),
                {"past": datetime.now(UTC) - timedelta(minutes=10), "qid": uuid.UUID(quote_id)},
            )
            session.commit()

        expired_order_res = client.post(
            "/api/v1/orders",
            headers={**CSRF_HEADERS, "Idempotency-Key": f"idem-exp-{uuid.uuid4().hex[:8]}"},
            json={"quote_id": quote_id, "address_id": address_id, "payment_method": "cod"},
        )
        assert expired_order_res.status_code in (409, 422)


def test_live_f16_order_receipt_ownership_and_immutable_snapshots(
    live_client: TestClient,
    pg_engine: Engine,
) -> None:
    """Verify F16 order receipt fields, strict ownership, invalid UUID, and immutable snapshots."""
    _, _, variant_id = _seed_catalogue_item(pg_engine, stock_on_hand=5, price_minor=15000)
    owner_client = live_client
    with TestClient(live_client.app) as other_client:
        # 1. Register owner & another customer
        r1 = owner_client.post(
            "/api/v1/auth/register",
            headers=CSRF_HEADERS,
            json={
                "name": "F16 Owner",
                "email": "f16owner@example.com",
                "phone": "9811111111",
                "password": "strongpassword123",
            },
        )
        assert r1.status_code == 201
        r2 = other_client.post(
            "/api/v1/auth/register",
            headers=CSRF_HEADERS,
            json={
                "name": "F16 Other",
                "email": "f16other@example.com",
                "phone": "9822222222",
                "password": "strongpassword123",
            },
        )
        assert r2.status_code == 201

        # 2. Owner adds address, cart item, and places order
        addr_res = owner_client.post(
            "/api/v1/addresses",
            headers=CSRF_HEADERS,
            json={
                "recipient_name": "F16 Owner",
                "phone": "9811111111",
                "line1": "44 Residency Rd",
                "locality": "Camp",
                "city": "Pune",
                "pincode": "411001",
                "is_default": True,
            },
        )
        assert addr_res.status_code == 201
        address_id = addr_res.json()["id"]

        cart_res = owner_client.put(
            f"/api/v1/cart/items/{variant_id}",
            headers=CSRF_HEADERS,
            json={"quantity": 2},
        )
        assert cart_res.status_code == 200

        order_res = owner_client.post(
            "/api/v1/orders",
            headers={**CSRF_HEADERS, "Idempotency-Key": f"idem-f16-{uuid.uuid4().hex[:8]}"},
            json={"address_id": address_id, "payment_method": "cod"},
        )
        assert order_res.status_code == 201
        order_id = order_res.json()["id"]

        # 3. Mutate underlying product name and variant price in DB after order creation
        with Session(pg_engine) as session:
            session.execute(
                text(
                    "UPDATE product_variants SET price_minor = 99900, unit = '5 kg' "
                    "WHERE id = :vid"
                ),
                {"vid": uuid.UUID(variant_id)},
            )
            session.execute(
                text("UPDATE products SET name = 'Renamed Product'"),
            )
            session.commit()

        # 4. Owned order detail returns complete persisted receipt & immutable snapshots
        receipt_res = owner_client.get(f"/api/v1/orders/{order_id}")
        assert receipt_res.status_code == 200
        receipt = receipt_res.json()
        assert receipt["id"] == order_id
        assert receipt["payment_method"] == "cod"
        assert receipt["subtotal"] == {"amount_minor": 30000, "currency": "INR"}
        assert receipt["discount"] == {"amount_minor": 0, "currency": "INR"}
        assert receipt["delivery_fee"] == {"amount_minor": 0, "currency": "INR"}
        assert receipt["tax"] == {"amount_minor": 0, "currency": "INR"}
        assert receipt["wallet_applied"] == {"amount_minor": 0, "currency": "INR"}
        assert receipt["total"] == {"amount_minor": 30000, "currency": "INR"}
        assert receipt["amount_due"] == {"amount_minor": 30000, "currency": "INR"}
        assert receipt["address_snapshot"]["city"] == "Pune"
        assert receipt["address_snapshot"]["pincode"] == "411001"
        assert len(receipt["status_events"]) >= 1
        assert receipt["items"][0]["name"] != "Renamed Product"
        assert receipt["items"][0]["unit"] != "5 kg"
        assert receipt["items"][0]["unit_price"] == {"amount_minor": 15000, "currency": "INR"}

        # 5. Non-owned order returns 404
        forbidden_res = other_client.get(f"/api/v1/orders/{order_id}")
        _assert_error_envelope(forbidden_res, expected_status=404, expected_code="not_found")

        # 6. Invalid UUID returns 404
        invalid_res = owner_client.get("/api/v1/orders/not-a-valid-uuid")
        _assert_error_envelope(invalid_res, expected_status=404, expected_code="not_found")
