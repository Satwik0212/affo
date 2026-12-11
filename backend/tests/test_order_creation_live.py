"""Live PostgreSQL HTTP and concurrency tests for F15 checkout and order creation."""

import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AuthorizationError, InvalidStateTransitionError
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models.address import Address
from app.models.cart import Cart, CartItem
from app.models.category import Category
from app.models.checkout_quote import CheckoutQuote, CheckoutQuoteItem
from app.models.idempotency import IdempotencyRecord
from app.models.inventory import InventoryBalance
from app.models.inventory_movement import InventoryMovement
from app.models.inventory_reservation import InventoryReservation
from app.models.order import Order
from app.models.order_event import OrderStatusEvent
from app.models.order_item import OrderItem
from app.models.payment import PaymentAttempt
from app.models.product import Product
from app.models.product_variant import ProductVariant
from app.models.user import User
from app.services import orders as orders_service
from app.services import payments as payments_service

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
def clean_order_db(pg_engine: Engine) -> Generator[None, None, None]:
    def _truncate() -> None:
        with Session(pg_engine) as session:
            session.execute(delete(PaymentAttempt))
            session.execute(delete(OrderStatusEvent))
            session.execute(delete(InventoryMovement))
            session.execute(delete(InventoryReservation))
            session.execute(delete(OrderItem))
            session.execute(delete(Order))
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


def _seed_catalogue(pg_engine: Engine, *, on_hand: int = 10) -> str:
    with Session(pg_engine) as session:
        cat = Category(name="Produce", slug="produce", is_active=True)
        session.add(cat)
        session.flush()
        prod = Product(category_id=cat.id, name="Organic Tomato", slug="tomato", status="active")
        session.add(prod)
        session.flush()
        var = ProductVariant(
            product_id=prod.id,
            sku="SKU-TOM-500",
            label="500 g",
            unit="500 g",
            price_minor=6000,
            currency="INR",
            is_active=True,
        )
        session.add(var)
        session.flush()
        session.add(InventoryBalance(variant_id=var.id, on_hand=on_hand, reserved=0))
        session.commit()
        return str(var.id)


def test_live_f15_cod_order_idempotency_quote_guards_and_snapshots(
    pg_engine: Engine,
    clean_order_db: None,
) -> None:
    variant_id = _seed_catalogue(pg_engine, on_hand=5)
    with Session(pg_engine) as session:
        user_a = User(
            name="Order User A",
            phone="9801000001",
            email="order_a@example.com",
            password_hash=hash_password("strongpassword123"),
            role="customer",
            status="active",
        )
        user_b = User(
            name="Order User B",
            phone="9801000002",
            email="order_b@example.com",
            password_hash=hash_password("strongpassword123"),
            role="customer",
            status="active",
        )
        session.add_all([user_a, user_b])
        session.flush()
        addr_a1 = Address(
            user_id=user_a.id,
            recipient_name="Order User A",
            phone="9801000001",
            line1="10 MG Road",
            locality="Camp",
            city="Pune",
            pincode="411001",
            is_default=True,
        )
        addr_a2 = Address(
            user_id=user_a.id,
            recipient_name="Order User A2",
            phone="9801000001",
            line1="22 FC Road",
            locality="Deccan",
            city="Pune",
            pincode="411004",
            is_default=False,
        )
        addr_b = Address(
            user_id=user_b.id,
            recipient_name="Order User B",
            phone="9801000002",
            line1="99 Park St",
            locality="Center",
            city="Pune",
            pincode="411002",
            is_default=True,
        )
        from app.models.serviceability import ServiceablePincode

        session.add_all(
            [
                ServiceablePincode(
                    pincode=pin,
                    city="Pune",
                    state="Maharashtra",
                    is_active=True,
                    min_order_minor=0,
                    delivery_fee_minor=0,
                )
                for pin in ("411001", "411004", "411002")
            ]
        )
        session.add_all([addr_a1, addr_a2, addr_b])
        session.commit()
        user_a_id = user_a.id
        addr_a1_id = str(addr_a1.id)
        addr_a2_id = str(addr_a2.id)
        addr_b_id = str(addr_b.id)

    # Unauthenticated -> 401
    with _make_client(pg_engine) as anon:
        unauth = anon.post(
            "/api/v1/orders",
            headers={**CSRF_HEADERS, "Idempotency-Key": "k-unauth"},
            json={"address_id": addr_a1_id, "payment_method": "cod"},
        )
        assert unauth.status_code == 401

    with _make_client(pg_engine) as client_a, _make_client(pg_engine) as client_b:
        assert (
            client_a.post(
                "/api/v1/auth/login",
                headers=CSRF_HEADERS,
                json={"identifier": "9801000001", "password": "strongpassword123"},
            ).status_code
            == 200
        )
        assert (
            client_b.post(
                "/api/v1/auth/login",
                headers=CSRF_HEADERS,
                json={"identifier": "9801000002", "password": "strongpassword123"},
            ).status_code
            == 200
        )

        # Add 2 units for User A
        assert (
            client_a.put(
                f"/api/v1/cart/items/{variant_id}",
                headers=CSRF_HEADERS,
                json={"quantity": 2},
            ).status_code
            == 200
        )

        # Invalid payment_method -> 422
        assert (
            client_a.post(
                "/api/v1/orders",
                headers={**CSRF_HEADERS, "Idempotency-Key": "k-bad-pm"},
                json={"address_id": addr_a1_id, "payment_method": "upi"},
            ).status_code
            == 422
        )

        # Unsupported slot_id, coupon_code, positive wallet_amount_minor -> 422
        for field, val in [
            ("slot_id", "slot-1"),
            ("coupon_code", "ANNA10"),
            ("wallet_amount_minor", 500),
        ]:
            bad_field = client_a.post(
                "/api/v1/orders",
                headers={**CSRF_HEADERS, "Idempotency-Key": f"k-{field}"},
                json={"address_id": addr_a1_id, "payment_method": "cod", field: val},
            )
            assert bad_field.status_code == 422

        # Non-owned address -> 403; missing address -> 404
        assert (
            client_a.post(
                "/api/v1/orders",
                headers={**CSRF_HEADERS, "Idempotency-Key": "k-addr-b"},
                json={"address_id": addr_b_id, "payment_method": "cod"},
            ).status_code
            == 403
        )
        assert (
            client_a.post(
                "/api/v1/orders",
                headers={**CSRF_HEADERS, "Idempotency-Key": "k-addr-404"},
                json={"address_id": str(uuid.uuid4()), "payment_method": "cod"},
            ).status_code
            == 404
        )

        # Create quote for User A on addr_a1
        q_res = client_a.post(
            "/api/v1/checkout/quote",
            headers=CSRF_HEADERS,
            json={"address_id": addr_a1_id},
        )
        assert q_res.status_code == 200
        quote_id = q_res.json()["quote_id"]

        # Quote owned by User A cannot be used by User B -> 403
        assert (
            client_b.put(
                f"/api/v1/cart/items/{variant_id}",
                headers=CSRF_HEADERS,
                json={"quantity": 1},
            ).status_code
            == 200
        )
        assert (
            client_b.post(
                "/api/v1/orders",
                headers={**CSRF_HEADERS, "Idempotency-Key": "k-other-quote"},
                json={"address_id": addr_b_id, "quote_id": quote_id, "payment_method": "cod"},
            ).status_code
            == 403
        )

        # Quote address mismatch -> 422
        assert (
            client_a.post(
                "/api/v1/orders",
                headers={**CSRF_HEADERS, "Idempotency-Key": "k-quote-mismatch"},
                json={"address_id": addr_a2_id, "quote_id": quote_id, "payment_method": "cod"},
            ).status_code
            == 422
        )

        # Quote with issues -> 409
        with Session(pg_engine) as session:
            q_obj = session.get(CheckoutQuote, uuid.UUID(quote_id))
            assert q_obj is not None
            q_obj.issues = ["Insufficient stock"]
            session.commit()
        assert (
            client_a.post(
                "/api/v1/orders",
                headers={**CSRF_HEADERS, "Idempotency-Key": "k-quote-issues"},
                json={"address_id": addr_a1_id, "quote_id": quote_id, "payment_method": "cod"},
            ).status_code
            == 409
        )

        # Clear issues and expire quote -> 409
        with Session(pg_engine) as session:
            q_obj = session.get(CheckoutQuote, uuid.UUID(quote_id))
            assert q_obj is not None
            q_obj.issues = []
            q_obj.expires_at = datetime.now(UTC) - timedelta(minutes=5)
            session.commit()
        assert (
            client_a.post(
                "/api/v1/orders",
                headers={**CSRF_HEADERS, "Idempotency-Key": "k-quote-expired"},
                json={"address_id": addr_a1_id, "quote_id": quote_id, "payment_method": "cod"},
            ).status_code
            == 409
        )

        # Fresh quote & valid COD order creation -> 201
        fresh_q = client_a.post(
            "/api/v1/checkout/quote",
            headers=CSRF_HEADERS,
            json={"address_id": addr_a1_id},
        )
        assert fresh_q.status_code == 200
        fresh_qid = fresh_q.json()["quote_id"]

        idem_headers = {**CSRF_HEADERS, "Idempotency-Key": "k-order-success"}
        created = client_a.post(
            "/api/v1/orders",
            headers=idem_headers,
            json={"address_id": addr_a1_id, "quote_id": fresh_qid, "payment_method": "cod"},
        )
        assert created.status_code == 201
        order_body = created.json()
        assert order_body["status"] == "confirmed"
        assert order_body["payment_status"] == "cod_pending"
        assert order_body["payment_method"] == "cod"
        assert order_body["total"] == {"amount_minor": 12000, "currency": "INR"}

        # Cart is cleared atomically after order creation
        assert client_a.get("/api/v1/cart").json() == {"items": []}

        # Idempotency replay returns 201 with same order id & number
        replayed = client_a.post(
            "/api/v1/orders",
            headers=idem_headers,
            json={"address_id": addr_a1_id, "quote_id": fresh_qid, "payment_method": "cod"},
        )
        assert replayed.status_code == 201
        assert replayed.json()["id"] == order_body["id"]

        # Reusing same Idempotency-Key with different payload -> 409
        conflict = client_a.post(
            "/api/v1/orders",
            headers=idem_headers,
            json={"address_id": addr_a2_id, "quote_id": fresh_qid, "payment_method": "cod"},
        )
        assert conflict.status_code == 409

        # Mutate product price in DB; persisted order snapshot remains immutable
        with Session(pg_engine) as session:
            session.execute(
                text("UPDATE product_variants SET price_minor = 99900 WHERE id = :vid"),
                {"vid": uuid.UUID(variant_id)},
            )
            session.commit()
        fetched = client_a.get(f"/api/v1/orders/{order_body['id']}")
        assert fetched.status_code == 200
        assert fetched.json()["items"][0]["unit_price"] == {"amount_minor": 6000, "currency": "INR"}

        # Invalid COD state transitions & non-admin capture rejected
        with Session(pg_engine) as session:
            order_uuid = uuid.UUID(order_body["id"])
            with pytest.raises(InvalidStateTransitionError):
                orders_service.transition_order_status(
                    session,
                    order_id=order_uuid,
                    to_status="delivered",
                    actor_user_id=user_a_id,
                )
            with pytest.raises(AuthorizationError):
                payments_service.capture_cod_payment(
                    session,
                    order_id=order_uuid,
                    actor_user_id=user_a_id,
                    reason="Not admin",
                )


def test_concurrent_order_creation_prevents_oversell(
    pg_engine: Engine,
    clean_order_db: None,
) -> None:
    variant_id = _seed_catalogue(pg_engine, on_hand=3)
    user_credentials: list[tuple[str, str]] = []

    with Session(pg_engine) as session:
        for idx in range(5):
            phone = f"980200000{idx}"
            user = User(
                name=f"Buyer {idx}",
                phone=phone,
                email=f"buyer{idx}@example.com",
                password_hash=hash_password("strongpassword123"),
                role="customer",
                status="active",
            )
            session.add(user)
            session.flush()
            addr = Address(
                user_id=user.id,
                recipient_name=f"Buyer {idx}",
                phone=phone,
                line1=f"{idx} Market Rd",
                locality="Area",
                city="Pune",
                pincode="411001",
                is_default=True,
            )
            session.add(addr)
            session.flush()
            user_credentials.append((phone, str(addr.id)))
        session.commit()

    def _buy(item: tuple[str, str]) -> int:
        phone, addr_id = item
        with _make_client(pg_engine) as client:
            assert (
                client.post(
                    "/api/v1/auth/login",
                    headers=CSRF_HEADERS,
                    json={"identifier": phone, "password": "strongpassword123"},
                ).status_code
                == 200
            )
            assert (
                client.put(
                    f"/api/v1/cart/items/{variant_id}",
                    headers=CSRF_HEADERS,
                    json={"quantity": 1},
                ).status_code
                == 200
            )
            res = client.post(
                "/api/v1/orders",
                headers={**CSRF_HEADERS, "Idempotency-Key": f"conc-{phone}"},
                json={"address_id": addr_id, "payment_method": "cod"},
            )
            return res.status_code

    with ThreadPoolExecutor(max_workers=5) as pool:
        statuses = list(pool.map(_buy, user_credentials))

    assert statuses.count(201) == 3
    assert statuses.count(409) == 2

    with Session(pg_engine) as session:
        bal = session.get(InventoryBalance, uuid.UUID(variant_id))
        assert bal is not None
        assert bal.on_hand == 3
        assert bal.reserved == 3
        orders = session.scalars(select(Order)).all()
        assert len(orders) == 3
