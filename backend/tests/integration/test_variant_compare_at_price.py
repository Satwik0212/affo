"""Live PostgreSQL integration tests for ProductVariant.compare_at_price_minor."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models.category import Category
from app.models.delivery_slot import DeliverySlot
from app.models.inventory import InventoryBalance
from app.models.serviceability import ServiceablePincode
from app.models.user import User
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target

CSRF_HEADERS = {"Origin": "http://localhost:5173"}


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured.")
    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")
    engine = create_engine(test_db_url, pool_pre_ping=True)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def clean_db(pg_engine: Engine) -> Generator[None, None, None]:
    def _truncate() -> None:
        with pg_engine.begin() as conn:
            conn.execute(
                text(
                    "TRUNCATE TABLE audit_events, notifications, idempotency_records, "
                    "payment_events, payment_attempts, inventory_reservations, "
                    "order_status_events, order_items, orders, checkout_quote_items, "
                    "checkout_quotes, cart_items, carts, "
                    "inventory_movements, inventory_balances, product_media, product_variants, "
                    "products, categories, serviceable_pincodes, delivery_slots, addresses, "
                    "user_sessions, deletion_requests, users RESTART IDENTITY CASCADE"
                )
            )

    rate_limiter.clear()
    _truncate()
    try:
        yield
    finally:
        _truncate()
        rate_limiter.clear()


def _make_client(pg_engine: Engine) -> TestClient:
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        with Session(pg_engine, expire_on_commit=False) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def _seed_user(pg_engine: Engine, *, name: str, phone: str, email: str, role: str) -> User:
    with Session(pg_engine, expire_on_commit=False) as session:
        user = User(
            name=name,
            phone=phone,
            email=email,
            password_hash=hash_password("strongpassword123"),
            role=role,
            status="active",
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return user


def test_compare_at_price_crud_validation_and_dto_shapes(
    pg_engine: Engine,
    clean_db: None,
) -> None:
    _seed_user(
        pg_engine,
        name="MRP Admin",
        phone="+919800011111",
        email="mrp_admin@example.com",
        role="admin",
    )
    with Session(pg_engine, expire_on_commit=False) as session:
        cat = Category(name="Vegetables", slug="veg-mrp", is_active=True)
        session.add(cat)
        session.commit()
        category_id = str(cat.id)

    with _make_client(pg_engine) as admin:
        login = admin.post(
            "/api/v1/auth/login",
            json={"identifier": "mrp_admin@example.com", "password": "strongpassword123"},
            headers=CSRF_HEADERS,
        )
        assert login.status_code == 200

        # Invalid create: compare_at_price_minor <= price_minor
        for bad_mrp in (10000, 9000):
            bad = admin.post(
                "/api/v1/admin/products",
                json={
                    "name": "Tomatoes",
                    "description": "Fresh",
                    "category_id": category_id,
                    "unit": "500 g",
                    "price_minor": 10000,
                    "compare_at_price_minor": bad_mrp,
                    "is_active": True,
                },
                headers=CSRF_HEADERS,
            )
            assert bad.status_code == 422

        # Valid create: compare_at_price_minor > price_minor
        created = admin.post(
            "/api/v1/admin/products",
            json={
                "name": "Organic Tomatoes",
                "description": "Farm fresh",
                "category_id": category_id,
                "unit": "500 g",
                "price_minor": 8000,
                "compare_at_price_minor": 12000,
                "is_active": True,
            },
            headers=CSRF_HEADERS,
        )
        assert created.status_code == 201, created.text
        prod = created.json()
        prod_id = prod["id"]
        assert prod["variants"][0]["price"] == {"amount_minor": 8000, "currency": "INR"}
        assert prod["variants"][0]["compare_at_price"] == {
            "amount_minor": 12000,
            "currency": "INR",
        }

        # Public list and detail include compare_at_price
        pub_list = admin.get("/api/v1/products")
        assert pub_list.status_code == 200
        assert pub_list.json()["items"][0]["variants"][0]["compare_at_price"] == {
            "amount_minor": 12000,
            "currency": "INR",
        }
        pub_detail = admin.get(f"/api/v1/products/{prod_id}")
        assert pub_detail.status_code == 200
        assert pub_detail.json()["variants"][0]["compare_at_price"] == {
            "amount_minor": 12000,
            "currency": "INR",
        }

        # Admin list and detail include compare_at_price
        adm_list = admin.get("/api/v1/admin/products")
        assert adm_list.status_code == 200
        assert adm_list.json()["items"][0]["variants"][0]["compare_at_price"] == {
            "amount_minor": 12000,
            "currency": "INR",
        }
        adm_detail = admin.get(f"/api/v1/admin/products/{prod_id}")
        assert adm_detail.status_code == 200
        assert adm_detail.json()["variants"][0]["compare_at_price"] == {
            "amount_minor": 12000,
            "currency": "INR",
        }

        # Omitted compare_at_price_minor on PATCH preserves existing MRP
        omit_patch = admin.patch(
            f"/api/v1/admin/products/{prod_id}",
            json={"name": "Organic Tomatoes Updated"},
            headers=CSRF_HEADERS,
        )
        assert omit_patch.status_code == 200
        assert omit_patch.json()["variants"][0]["compare_at_price"] == {
            "amount_minor": 12000,
            "currency": "INR",
        }

        # Invalid lower/equal MRP on PATCH returns 422
        bad_patch = admin.patch(
            f"/api/v1/admin/products/{prod_id}",
            json={"price_minor": 8000, "compare_at_price_minor": 8000},
            headers=CSRF_HEADERS,
        )
        assert bad_patch.status_code == 422

        # Raising price_minor >= existing MRP without updating MRP returns 422
        bad_price_raise = admin.patch(
            f"/api/v1/admin/products/{prod_id}",
            json={"price_minor": 12000},
            headers=CSRF_HEADERS,
        )
        assert bad_price_raise.status_code == 422

        # Valid PATCH update of MRP
        good_patch = admin.patch(
            f"/api/v1/admin/products/{prod_id}",
            json={"compare_at_price_minor": 15000},
            headers=CSRF_HEADERS,
        )
        assert good_patch.status_code == 200
        assert good_patch.json()["variants"][0]["compare_at_price"] == {
            "amount_minor": 15000,
            "currency": "INR",
        }

        # Explicit null on PATCH clears compare_at_price
        clear_patch = admin.patch(
            f"/api/v1/admin/products/{prod_id}",
            json={"compare_at_price_minor": None},
            headers=CSRF_HEADERS,
        )
        assert clear_patch.status_code == 200
        assert clear_patch.json()["variants"][0]["compare_at_price"] is None


def test_compare_at_price_never_affects_cart_quote_order_cod_or_receipt(
    pg_engine: Engine,
    clean_db: None,
) -> None:
    _seed_user(
        pg_engine,
        name="MRP Admin",
        phone="+919800022221",
        email="mrp_admin2@example.com",
        role="admin",
    )
    _seed_user(
        pg_engine,
        name="MRP Customer",
        phone="+919800022222",
        email="mrp_customer@example.com",
        role="customer",
    )

    tomorrow = datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)

    with Session(pg_engine, expire_on_commit=False) as session:
        cat = Category(name="Oils", slug="oils-mrp", is_active=True)
        session.add(cat)
        session.flush()
        category_id = str(cat.id)
        session.add(
            ServiceablePincode(
                pincode="560001",
                city="Bengaluru",
                state="Karnataka",
                is_active=True,
                min_order_minor=10000,
                delivery_fee_minor=2500,
            )
        )
        slot = DeliverySlot(
            slot_date=tomorrow,
            label="Morning",
            start_time=time(7, 0),
            end_time=time(10, 0),
            cutoff_time=time(6, 0),
            capacity=10,
            reserved_count=0,
            is_active=True,
        )
        session.add(slot)
        session.commit()
        slot_id = str(slot.id)

    with _make_client(pg_engine) as admin:
        assert (
            admin.post(
                "/api/v1/auth/login",
                json={"identifier": "mrp_admin2@example.com", "password": "strongpassword123"},
                headers=CSRF_HEADERS,
            ).status_code
            == 200
        )
        created = admin.post(
            "/api/v1/admin/products",
            json={
                "name": "Cold-Pressed Oil",
                "description": "Pure",
                "category_id": category_id,
                "unit": "1 L",
                "price_minor": 20000,
                "compare_at_price_minor": 35000,
                "is_active": True,
            },
            headers=CSRF_HEADERS,
        )
        assert created.status_code == 201
        variant_id = created.json()["variants"][0]["id"]

    with Session(pg_engine) as session:
        bal = session.get(InventoryBalance, uuid.UUID(variant_id))
        assert bal is not None
        bal.on_hand = 20
        session.commit()

    with _make_client(pg_engine) as cust:
        assert (
            cust.post(
                "/api/v1/auth/login",
                json={
                    "identifier": "mrp_customer@example.com",
                    "password": "strongpassword123",
                },
                headers=CSRF_HEADERS,
            ).status_code
            == 200
        )
        addr = cust.post(
            "/api/v1/addresses",
            json={
                "recipient_name": "MRP Customer",
                "phone": "9800022222",
                "line1": "101 Test Lane",
                "locality": "MG Road",
                "city": "Bengaluru",
                "pincode": "560001",
                "is_default": True,
            },
            headers=CSRF_HEADERS,
        )
        assert addr.status_code == 201
        address_id = addr.json()["id"]

        cart = cust.put(
            f"/api/v1/cart/items/{variant_id}",
            json={"quantity": 2},
            headers=CSRF_HEADERS,
        )
        assert cart.status_code == 200
        cart_item = cart.json()["items"][0]
        assert cart_item["display_price"]["amount_minor"] == 20000
        assert cart_item["display_price"]["amount_minor"] * cart_item["quantity"] == 40000

        quote = cust.post(
            "/api/v1/checkout/quote",
            json={"address_id": address_id, "slot_id": slot_id},
            headers={**CSRF_HEADERS, "Idempotency-Key": str(uuid.uuid4())},
        )
        assert quote.status_code == 200
        q_json = quote.json()
        assert q_json["subtotal"]["amount_minor"] == 40000
        assert q_json["delivery_fee"]["amount_minor"] == 2500
        assert q_json["total"]["amount_minor"] == 42500
        assert q_json["amount_due"]["amount_minor"] == 42500

        order = cust.post(
            "/api/v1/orders",
            json={
                "address_id": address_id,
                "slot_id": slot_id,
                "payment_method": "cod",
                "quote_id": q_json["quote_id"],
            },
            headers={**CSRF_HEADERS, "Idempotency-Key": str(uuid.uuid4())},
        )
        assert order.status_code == 201
        o_json = order.json()
        order_id = o_json["id"]
        assert o_json["total"]["amount_minor"] == 42500
        assert o_json["amount_due"]["amount_minor"] == 42500

        receipt = cust.get(f"/api/v1/orders/{order_id}/invoice")
        assert receipt.status_code == 200
        html = receipt.text
        assert "425.00" in html
        assert "700.00" not in html
