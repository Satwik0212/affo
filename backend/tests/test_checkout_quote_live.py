"""Live PostgreSQL HTTP and concurrency tests for F14 checkout quotes."""

import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models.address import Address
from app.models.cart import Cart, CartItem
from app.models.category import Category
from app.models.checkout_quote import CheckoutQuote, CheckoutQuoteItem
from app.models.idempotency import IdempotencyRecord
from app.models.inventory import InventoryBalance
from app.models.product import Product
from app.models.product_variant import ProductVariant
from app.models.user import User

CSRF_HEADERS = {"Origin": "http://localhost:5173"}


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured.")
    engine = create_engine(test_db_url, pool_pre_ping=True)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def clean_quote_db(pg_engine: Engine) -> Generator[None, None, None]:
    def _truncate() -> None:
        with Session(pg_engine) as session:
            session.execute(delete(IdempotencyRecord))
            session.execute(delete(CheckoutQuoteItem))
            session.execute(delete(CheckoutQuote))
            session.execute(delete(CartItem))
            session.execute(delete(Cart))
            session.execute(delete(Address))
            session.execute(delete(InventoryBalance))
            session.execute(delete(ProductVariant))
            session.execute(delete(Product))
            session.execute(delete(Category))
            session.execute(delete(User))
            session.commit()

    _truncate()
    yield
    _truncate()


def _make_client(pg_engine: Engine) -> TestClient:
    app = create_app()

    def _override_db() -> Generator[Session, None, None]:
        session = Session(pg_engine)
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_db
    return TestClient(app)


def _seed_quote_scenario(pg_engine: Engine) -> dict[str, str]:
    with Session(pg_engine) as session:
        user_a = User(
            name="Quote User A",
            phone="9800111111",
            email="quote_a@example.com",
            password_hash=hash_password("strongpassword123"),
            role="customer",
            status="active",
        )
        user_b = User(
            name="Quote User B",
            phone="9800222222",
            email="quote_b@example.com",
            password_hash=hash_password("strongpassword123"),
            role="customer",
            status="active",
        )
        cat = Category(name="Fruits", slug="fruits", is_active=True)
        session.add_all([user_a, user_b, cat])
        session.flush()

        addr_a = Address(
            user_id=user_a.id,
            recipient_name="Quote User A",
            phone="9800111111",
            line1="10 MG Road",
            locality="Camp",
            city="Pune",
            pincode="411001",
            is_default=True,
        )
        addr_b = Address(
            user_id=user_b.id,
            recipient_name="Quote User B",
            phone="9800222222",
            line1="20 FC Road",
            locality="Deccan",
            city="Pune",
            pincode="411004",
            is_default=True,
        )
        prod = Product(category_id=cat.id, name="Mango", slug="mango", status="active")
        from app.models.serviceability import ServiceablePincode

        for pin in ("411001", "411004"):
            if (
                session.scalar(
                    select(ServiceablePincode).where(ServiceablePincode.pincode == pin)
                )
                is None
            ):
                session.add(
                    ServiceablePincode(
                        pincode=pin,
                        city="Pune",
                        state="Maharashtra",
                        is_active=True,
                        min_order_minor=0,
                        delivery_fee_minor=0,
                    )
                )
        session.add_all([addr_a, addr_b, prod])
        session.flush()

        var = ProductVariant(
            product_id=prod.id,
            sku="SKU-MANG-1",
            label="1 kg",
            unit="1 kg",
            price_minor=25000,
            currency="INR",
            is_active=True,
        )
        session.add(var)
        session.flush()
        session.add(InventoryBalance(variant_id=var.id, on_hand=4, reserved=1))
        session.commit()
        return {
            "user_a_id": str(user_a.id),
            "addr_a_id": str(addr_a.id),
            "addr_b_id": str(addr_b.id),
            "variant_id": str(var.id),
            "prod_id": str(prod.id),
        }


def test_live_checkout_quote_pricing_issues_auth_and_idempotency(
    pg_engine: Engine,
    clean_quote_db: None,
) -> None:
    data = _seed_quote_scenario(pg_engine)
    addr_a_id = data["addr_a_id"]
    addr_b_id = data["addr_b_id"]
    variant_id = data["variant_id"]
    user_a_id = uuid.UUID(data["user_a_id"])

    with _make_client(pg_engine) as anon_client:
        unauth = anon_client.post(
            "/api/v1/checkout/quote",
            headers=CSRF_HEADERS,
            json={"address_id": addr_a_id},
        )
        assert unauth.status_code == 401

    with _make_client(pg_engine) as client_a:
        assert (
            client_a.post(
                "/api/v1/auth/login",
                headers=CSRF_HEADERS,
                json={"identifier": "9800111111", "password": "strongpassword123"},
            ).status_code
            == 200
        )

        # Empty cart -> 422
        empty = client_a.post(
            "/api/v1/checkout/quote",
            headers=CSRF_HEADERS,
            json={"address_id": addr_a_id},
        )
        assert empty.status_code == 422

        # Add 2 units (available = 4 - 1 = 3)
        assert (
            client_a.put(
                f"/api/v1/cart/items/{variant_id}",
                headers=CSRF_HEADERS,
                json={"quantity": 2},
            ).status_code
            == 200
        )

        # Malformed address_id & blank Idempotency-Key -> 422
        assert (
            client_a.post(
                "/api/v1/checkout/quote",
                headers=CSRF_HEADERS,
                json={"address_id": "not-a-uuid"},
            ).status_code
            == 422
        )
        assert (
            client_a.post(
                "/api/v1/checkout/quote",
                headers={**CSRF_HEADERS, "Idempotency-Key": "   "},
                json={"address_id": addr_a_id},
            ).status_code
            == 422
        )

        # Unsupported coupon_code, slot_id, wallet_amount_minor -> 422
        for field, val in [
            ("coupon_code", "ANNA10"),
            ("slot_id", "slot-1"),
            ("wallet_amount_minor", 100),
        ]:
            bad = client_a.post(
                "/api/v1/checkout/quote",
                headers=CSRF_HEADERS,
                json={"address_id": addr_a_id, field: val},
            )
            assert bad.status_code == 422
            assert bad.json()["error"]["code"] == "validation_error"

        # Non-owned address -> 403; non-existent address -> 404
        assert (
            client_a.post(
                "/api/v1/checkout/quote",
                headers=CSRF_HEADERS,
                json={"address_id": addr_b_id},
            ).status_code
            == 403
        )
        assert (
            client_a.post(
                "/api/v1/checkout/quote",
                headers=CSRF_HEADERS,
                json={"address_id": str(uuid.uuid4())},
            ).status_code
            == 404
        )

        # Valid quote with Idempotency-Key -> 200, exact server-side totals, replay + 409 conflict
        idem_headers = {**CSRF_HEADERS, "Idempotency-Key": "idem-quote-1"}
        q1 = client_a.post(
            "/api/v1/checkout/quote",
            headers=idem_headers,
            json={"address_id": addr_a_id},
        )
        assert q1.status_code == 200
        body = q1.json()
        assert body["subtotal"] == {"amount_minor": 50000, "currency": "INR"}
        assert body["discount"] == {"amount_minor": 0, "currency": "INR"}
        assert body["delivery_fee"] == {"amount_minor": 0, "currency": "INR"}
        assert body["tax"] == {"amount_minor": 0, "currency": "INR"}
        assert body["wallet_applied"] == {"amount_minor": 0, "currency": "INR"}
        assert body["total"] == {"amount_minor": 50000, "currency": "INR"}
        assert body["amount_due"] == {"amount_minor": 50000, "currency": "INR"}
        assert body["issues"] == []
        assert body["expires_at"] is not None

        q1_replay = client_a.post(
            "/api/v1/checkout/quote",
            headers=idem_headers,
            json={"address_id": addr_a_id},
        )
        assert q1_replay.status_code == 200
        assert q1_replay.json()["quote_id"] == body["quote_id"]

        # Same key with different payload -> 409
        q1_conflict = client_a.post(
            "/api/v1/checkout/quote",
            headers=idem_headers,
            json={"address_id": addr_b_id},
        )
        assert q1_conflict.status_code == 409
        assert q1_conflict.json()["error"]["code"] == "idempotency_conflict"

        # Stale/insufficient inventory surfaces in issues[]
        assert (
            client_a.put(
                f"/api/v1/cart/items/{variant_id}",
                headers=CSRF_HEADERS,
                json={"quantity": 5},
            ).status_code
            == 200
        )
        q_stale = client_a.post(
            "/api/v1/checkout/quote",
            headers=CSRF_HEADERS,
            json={"address_id": addr_a_id},
        )
        assert q_stale.status_code == 200
        assert len(q_stale.json()["issues"]) == 1
        assert "Insufficient stock" in q_stale.json()["issues"][0]

        with Session(pg_engine) as session:
            persisted = session.scalars(
                select(CheckoutQuote).where(CheckoutQuote.user_id == user_a_id)
            ).all()
            assert len(persisted) == 2


def test_concurrent_checkout_quote_requests_are_safe(
    pg_engine: Engine,
    clean_quote_db: None,
) -> None:
    data = _seed_quote_scenario(pg_engine)
    addr_a_id = data["addr_a_id"]
    variant_id = data["variant_id"]

    with _make_client(pg_engine) as setup_client:
        assert (
            setup_client.post(
                "/api/v1/auth/login",
                headers=CSRF_HEADERS,
                json={"identifier": "9800111111", "password": "strongpassword123"},
            ).status_code
            == 200
        )
        cookies = dict(setup_client.cookies)
        assert (
            setup_client.put(
                f"/api/v1/cart/items/{variant_id}",
                headers=CSRF_HEADERS,
                json={"quantity": 2},
            ).status_code
            == 200
        )

    def _quote_worker(_: int) -> tuple[int, str]:
        with _make_client(pg_engine) as client:
            client.cookies.update(cookies)
            res = client.post(
                "/api/v1/checkout/quote",
                headers={**CSRF_HEADERS, "Idempotency-Key": "concurrent-quote-key"},
                json={"address_id": addr_a_id},
            )
            return res.status_code, res.json()["quote_id"]

    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(_quote_worker, range(5)))

    assert all(status == 200 for status, _ in results)
    quote_ids = {qid for _, qid in results}
    assert len(quote_ids) == 1
