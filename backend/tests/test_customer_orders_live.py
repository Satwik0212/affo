"""Live PostgreSQL HTTP and concurrency tests for F17 customer orders."""

import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete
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
from app.models.inventory_movement import InventoryMovement
from app.models.inventory_reservation import InventoryReservation
from app.models.order import Order
from app.models.order_event import OrderStatusEvent
from app.models.order_item import OrderItem
from app.models.payment import PaymentAttempt
from app.models.product import Product
from app.models.product_variant import ProductVariant
from app.models.user import User
from app.services import checkout as checkout_service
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
def clean_f17_db(pg_engine: Engine) -> Generator[None, None, None]:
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


def _seed_user_and_product(pg_engine: Engine) -> dict[str, str]:
    with Session(pg_engine) as session:
        user_a = User(
            name="Cust A",
            phone="9803000001",
            email="f17_a@example.com",
            password_hash=hash_password("strongpassword123"),
            role="customer",
            status="active",
        )
        user_b = User(
            name="Cust B",
            phone="9803000002",
            email="f17_b@example.com",
            password_hash=hash_password("strongpassword123"),
            role="customer",
            status="active",
        )
        cat = Category(name="Grains", slug="grains", is_active=True)
        session.add_all([user_a, user_b, cat])
        session.flush()
        addr_a = Address(
            user_id=user_a.id,
            recipient_name="Cust A",
            phone="9803000001",
            line1="10 Market St",
            locality="Center",
            city="Pune",
            pincode="411001",
            is_default=True,
        )
        prod = Product(category_id=cat.id, name="Basmati Rice", slug="rice", status="active")
        session.add_all([addr_a, prod])
        session.flush()
        var = ProductVariant(
            product_id=prod.id,
            sku="SKU-RICE-1",
            label="1 kg",
            unit="1 kg",
            price_minor=12000,
            currency="INR",
            is_active=True,
        )
        session.add(var)
        session.flush()
        session.add(InventoryBalance(variant_id=var.id, on_hand=20, reserved=0))
        session.commit()
        return {
            "user_a_id": str(user_a.id),
            "addr_a_id": str(addr_a.id),
            "variant_id": str(var.id),
        }


def test_live_f17_keyset_pagination_detail_ownership_and_cancel(
    pg_engine: Engine,
    clean_f17_db: None,
) -> None:
    data = _seed_user_and_product(pg_engine)
    addr_a_id = data["addr_a_id"]
    variant_id = data["variant_id"]

    with _make_client(pg_engine) as anon:
        assert anon.get("/api/v1/orders").status_code == 401

    with _make_client(pg_engine) as client_a, _make_client(pg_engine) as client_b:
        assert (
            client_a.post(
                "/api/v1/auth/login",
                headers=CSRF_HEADERS,
                json={"identifier": "9803000001", "password": "strongpassword123"},
            ).status_code
            == 200
        )
        assert (
            client_b.post(
                "/api/v1/auth/login",
                headers=CSRF_HEADERS,
                json={"identifier": "9803000002", "password": "strongpassword123"},
            ).status_code
            == 200
        )

        # Create 3 orders for User A
        created_ids: list[str] = []
        for idx in range(3):
            assert (
                client_a.put(
                    f"/api/v1/cart/items/{variant_id}",
                    headers=CSRF_HEADERS,
                    json={"quantity": 1},
                ).status_code
                == 200
            )
            res = client_a.post(
                "/api/v1/orders",
                headers={**CSRF_HEADERS, "Idempotency-Key": f"f17-ord-{idx}"},
                json={"address_id": addr_a_id, "payment_method": "cod"},
            )
            assert res.status_code == 201
            created_ids.append(res.json()["id"])

        # Keyset pagination: page 1 (limit=2), page 2 (cursor)
        p1 = client_a.get("/api/v1/orders", params={"limit": 2})
        assert p1.status_code == 200
        p1_body = p1.json()
        assert len(p1_body["items"]) == 2
        assert p1_body["has_more"] is True
        assert p1_body["next_cursor"] is not None

        p2 = client_a.get("/api/v1/orders", params={"limit": 2, "cursor": p1_body["next_cursor"]})
        assert p2.status_code == 200
        p2_body = p2.json()
        assert len(p2_body["items"]) == 1
        assert p2_body["has_more"] is False
        assert p2_body["next_cursor"] is None
        all_listed = [x["id"] for x in p1_body["items"]] + [x["id"] for x in p2_body["items"]]
        assert set(all_listed) == set(created_ids)

        # Malformed cursor -> 422
        assert client_a.get("/api/v1/orders", params={"cursor": "bad-cursor"}).status_code == 422

        # User B sees 0 orders, gets 404 on detail, 403 on cancel
        assert client_b.get("/api/v1/orders").json()["items"] == []
        assert client_b.get(f"/api/v1/orders/{created_ids[0]}").status_code == 404
        assert (
            client_b.post(
                f"/api/v1/orders/{created_ids[0]}/cancel",
                headers=CSRF_HEADERS,
                json={"reason": "Not mine"},
            ).status_code
            == 403
        )
        assert client_a.get("/api/v1/orders/not-a-uuid").status_code == 404

        # Blank cancellation reason -> 422
        assert (
            client_a.post(
                f"/api/v1/orders/{created_ids[0]}/cancel",
                headers=CSRF_HEADERS,
                json={"reason": "   "},
            ).status_code
            == 422
        )

        # Cancel order 0 -> 200, cancellation_reason + status_events persisted, inventory released
        cancel_res = client_a.post(
            f"/api/v1/orders/{created_ids[0]}/cancel",
            headers=CSRF_HEADERS,
            json={"reason": "Changed delivery plan"},
        )
        assert cancel_res.status_code == 200
        c_body = cancel_res.json()
        assert c_body["status"] == "cancelled"
        assert c_body["payment_status"] == "cod_pending"
        assert c_body["cancellation_reason"] == "Changed delivery plan"
        assert [ev["to_status"] for ev in c_body["status_events"]] == ["confirmed", "cancelled"]

        # Repeat cancel -> 409
        assert (
            client_a.post(
                f"/api/v1/orders/{created_ids[0]}/cancel",
                headers=CSRF_HEADERS,
                json={"reason": "Again"},
            ).status_code
            == 409
        )

        # Transition order 1 to packed -> customer cancel rejected with 409
        with Session(pg_engine) as session:
            orders_service.transition_order_status(
                session,
                order_id=uuid.UUID(created_ids[1]),
                to_status="packed",
            )
            session.commit()
        assert (
            client_a.post(
                f"/api/v1/orders/{created_ids[1]}/cancel",
                headers=CSRF_HEADERS,
                json={"reason": "Too late"},
            ).status_code
            == 409
        )


def test_live_f17_captured_online_cancel_restocks_and_concurrent_cancel(
    pg_engine: Engine,
    clean_f17_db: None,
) -> None:
    data = _seed_user_and_product(pg_engine)
    user_a_id = uuid.UUID(data["user_a_id"])
    addr_a_id = uuid.UUID(data["addr_a_id"])
    variant_id = uuid.UUID(data["variant_id"])

    # Create a captured online order (via service layer) to verify restock & no fake refund
    with Session(pg_engine) as session:
        session.add(Cart(user_id=user_a_id))
        session.flush()
        cart = session.query(Cart).filter(Cart.user_id == user_a_id).one()
        session.add(CartItem(cart_id=cart.id, variant_id=variant_id, quantity=2))
        session.commit()

        created = checkout_service.create_order_from_cart(
            session,
            user_id=user_a_id,
            address_id=addr_a_id,
            payment_method="upi",
            idempotency_key="f17-upi-1",
            provider="cashfree",
        )
        order_id = created.order.id
        attempt = session.query(PaymentAttempt).filter(PaymentAttempt.order_id == order_id).one()
        payments_service.process_payment_webhook(
            session,
            provider="cashfree",
            provider_event_id="evt-f17-cap-1",
            event_type="payment.captured",
            payload={"status": "captured"},
            payment_attempt_id=attempt.id,
            amount_minor=24000,
            currency="INR",
        )
        session.commit()

    with _make_client(pg_engine) as client_a:
        assert (
            client_a.post(
                "/api/v1/auth/login",
                headers=CSRF_HEADERS,
                json={"identifier": "9803000001", "password": "strongpassword123"},
            ).status_code
            == 200
        )
        cookies = dict(client_a.cookies)

    def _cancel_worker(_: int) -> int:
        with _make_client(pg_engine) as c:
            c.cookies.update(cookies)
            res = c.post(
                f"/api/v1/orders/{order_id}/cancel",
                headers=CSRF_HEADERS,
                json={"reason": "Cancel paid order"},
            )
            return res.status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        statuses = list(pool.map(_cancel_worker, range(4)))

    assert statuses.count(200) == 1
    assert statuses.count(409) == 3

    with Session(pg_engine) as session:
        bal = session.get(InventoryBalance, variant_id)
        assert bal is not None
        assert bal.on_hand == 20
        assert bal.reserved == 0
        order = session.get(Order, order_id)
        assert order is not None
        assert order.status == "cancelled"
        assert order.payment_status == "captured"
        assert order.cancellation_reason == "Cancel paid order"
