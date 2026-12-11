"""Live PostgreSQL HTTP tests for F35 downloadable order receipt/invoice."""

import uuid
from collections.abc import Generator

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
def clean_f35_db(pg_engine: Engine) -> Generator[None, None, None]:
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


def _seed_users_and_product(pg_engine: Engine) -> dict[str, str]:
    with Session(pg_engine) as session:
        user_a = User(
            name="Cust A",
            phone="9803500001",
            email="f35_a@example.com",
            password_hash=hash_password("strongpassword123"),
            role="customer",
            status="active",
        )
        user_b = User(
            name="Cust B",
            phone="9803500002",
            email="f35_b@example.com",
            password_hash=hash_password("strongpassword123"),
            role="customer",
            status="active",
        )
        cat = Category(name="Grains", slug="f35-grains", is_active=True)
        session.add_all([user_a, user_b, cat])
        session.flush()

        addr_a = Address(
            user_id=user_a.id,
            recipient_name="Cust A <script>alert(1)</script>",
            phone="9803500001",
            line1="10 Market St",
            locality="Center",
            city="Pune",
            pincode="411001",
            is_default=True,
        )
        prod = Product(category_id=cat.id, name="Basmati Rice", slug="f35-rice", status="active")
        from sqlalchemy import select

        from app.models.serviceability import ServiceablePincode

        if (
            session.scalar(
                select(ServiceablePincode).where(ServiceablePincode.pincode == "411001")
            )
            is None
        ):
            session.add(
                ServiceablePincode(
                    pincode="411001",
                    city="Pune",
                    state="Maharashtra",
                    is_active=True,
                    min_order_minor=0,
                    delivery_fee_minor=0,
                )
            )
        session.add_all([addr_a, prod])
        session.flush()

        var = ProductVariant(
            product_id=prod.id,
            sku="SKU-F35-RICE-1",
            label="1 kg",
            unit="1 kg",
            price_minor=12550,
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
            "product_id": str(prod.id),
            "variant_id": str(var.id),
        }


def test_f35_receipt_auth_ownership_labeling_and_immutable_snapshots(
    pg_engine: Engine,
    clean_f35_db: None,
) -> None:
    data = _seed_users_and_product(pg_engine)
    user_a_id = uuid.UUID(data["user_a_id"])
    addr_a_id = uuid.UUID(data["addr_a_id"])
    product_id = uuid.UUID(data["product_id"])
    variant_id = uuid.UUID(data["variant_id"])

    with _make_client(pg_engine) as anon:
        assert anon.get(f"/api/v1/orders/{uuid.uuid4()}/invoice").status_code == 401

    with _make_client(pg_engine) as client_a, _make_client(pg_engine) as client_b:
        assert (
            client_a.post(
                "/api/v1/auth/login",
                headers=CSRF_HEADERS,
                json={"identifier": "9803500001", "password": "strongpassword123"},
            ).status_code
            == 200
        )
        assert (
            client_b.post(
                "/api/v1/auth/login",
                headers=CSRF_HEADERS,
                json={"identifier": "9803500002", "password": "strongpassword123"},
            ).status_code
            == 200
        )

        # User A places an order
        assert (
            client_a.put(
                f"/api/v1/cart/items/{variant_id}",
                headers=CSRF_HEADERS,
                json={"quantity": 2},
            ).status_code
            == 200
        )
        order_res = client_a.post(
            "/api/v1/orders",
            headers={**CSRF_HEADERS, "Idempotency-Key": "f35-receipt-ord-1"},
            json={"address_id": str(addr_a_id), "payment_method": "cod"},
        )
        assert order_res.status_code == 201
        order_body = order_res.json()
        order_id = order_body["id"]
        order_number = order_body["number"]

        # Mutate live product, variant, address, and user after order placement
        with Session(pg_engine) as session:
            prod = session.get(Product, product_id)
            var = session.get(ProductVariant, variant_id)
            addr = session.get(Address, addr_a_id)
            user_a = session.get(User, user_a_id)
            assert prod is not None and var is not None and addr is not None and user_a is not None
            prod.name = "Mutated Live Product"
            var.sku = "SKU-MUTATED-999"
            var.unit = "99 kg"
            var.price_minor = 99900
            addr.recipient_name = "Mutated Recipient"
            addr.line1 = "999 Changed Ave"
            user_a.name = "Mutated User Name"
            session.commit()

        # User B cannot access User A's receipt -> 404
        assert client_b.get(f"/api/v1/orders/{order_id}/invoice").status_code == 404
        # Missing or malformed order_id -> 404
        assert client_a.get(f"/api/v1/orders/{uuid.uuid4()}/invoice").status_code == 404
        assert client_a.get("/api/v1/orders/not-a-uuid/invoice").status_code == 404

        # User A downloads receipt -> 200 with attachment header and immutable snapshot data
        receipt_res = client_a.get(f"/api/v1/orders/{order_id}/invoice")
        assert receipt_res.status_code == 200
        assert receipt_res.headers["content-type"].startswith("text/html")
        assert (
            receipt_res.headers["content-disposition"]
            == f'attachment; filename="receipt-{order_number}.html"'
        )
        assert receipt_res.headers.get("cache-control") == "no-store"

        body = receipt_res.text
        # Order Receipt labeling (not a GST Tax Invoice)
        assert "Order Receipt" in body
        assert "not a GST Tax Invoice" in body
        assert "GSTIN" not in body

        # Snapshot values preserved
        assert order_number in body
        assert "Basmati Rice" in body
        assert "SKU-F35-RICE-1" in body
        assert "1 kg" in body
        assert "INR 125.50" in body
        assert "INR 251.00" in body
        assert "10 Market St" in body
        assert "Pune - 411001" in body
        # HTML-escaped recipient name
        assert "Cust A &lt;script&gt;alert(1)&lt;/script&gt;" in body
        assert "<script>alert(1)</script>" not in body

        # Mutated live values must NOT appear
        assert "Mutated Live Product" not in body
        assert "SKU-MUTATED-999" not in body
        assert "99 kg" not in body
        assert "INR 999.00" not in body
        assert "Mutated Recipient" not in body
        assert "999 Changed Ave" not in body
        assert "Mutated User Name" not in body
