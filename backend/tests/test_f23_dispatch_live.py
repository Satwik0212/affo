"""Live PostgreSQL integration tests for F23 WhatsApp dispatch sharing."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from urllib.parse import parse_qs, unquote, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models.audit_event import AuditEvent
from app.models.category import Category
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.product_variant import ProductVariant
from app.models.user import User
from app.models.user_session import UserSession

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
def clean_f23_db(pg_engine: Engine) -> Generator[None, None, None]:
    def _truncate() -> None:
        with Session(pg_engine) as session:
            session.execute(delete(AuditEvent))
            session.execute(delete(OrderItem))
            session.execute(delete(Order))
            session.execute(delete(ProductVariant))
            session.execute(delete(Product))
            session.execute(delete(Category))
            session.execute(delete(UserSession))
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


def _seed_user(
    session: Session,
    *,
    name: str,
    phone: str,
    email: str,
    role: str,
) -> User:
    user = User(
        name=name,
        phone=phone,
        email=email,
        password_hash=hash_password("StrongPass123!"),
        role=role,
        status="active",
    )
    session.add(user)
    session.flush()
    return user


def _login_client(pg_engine: Engine, *, identifier: str) -> TestClient:
    client = _make_client(pg_engine)
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": identifier, "password": "StrongPass123!"},
        headers=CSRF_HEADERS,
    )
    assert resp.status_code == 200, resp.text
    return client


def _seed_order_fixture(
    pg_engine: Engine,
    *,
    order_status: str = "confirmed",
    payment_method: str = "cod",
    payment_status: str = "cod_pending",
    total_minor: int = 58000,
    amount_due_minor: int = 58000,
) -> dict[str, str]:
    suffix = uuid.uuid4().hex[:8]
    with Session(pg_engine) as session:
        admin = _seed_user(
            session,
            name="Dispatch Admin",
            phone=f"+91980{suffix[:7]}",
            email=f"admin-f23-{suffix}@annapurna.test",
            role="admin",
        )
        customer = _seed_user(
            session,
            name="Aarav Sharma",
            phone=f"+91970{suffix[:7]}",
            email=f"cust-f23-{suffix}@annapurna.test",
            role="customer",
        )
        category = Category(
            name=f"Organic Grains {suffix}",
            slug=f"organic-grains-{suffix}",
            is_active=True,
        )
        session.add(category)
        session.flush()

        product = Product(
            category_id=category.id,
            name="Organic Sona Masoori Rice",
            slug=f"sona-masoori-{suffix}",
            status="active",
        )
        session.add(product)
        session.flush()

        variant_a = ProductVariant(
            product_id=product.id,
            sku=f"RICE-5KG-{suffix.upper()}",
            label="5 kg bag",
            unit="5 kg bag",
            price_minor=45000,
            currency="INR",
            is_active=True,
        )
        variant_b = ProductVariant(
            product_id=product.id,
            sku=f"DAL-1KG-{suffix.upper()}",
            label="1 kg pack",
            unit="1 kg pack",
            price_minor=13000,
            currency="INR",
            is_active=True,
        )
        session.add_all([variant_a, variant_b])
        session.flush()

        order = Order(
            order_number=f"ANN-2026-F23{suffix.upper()}",
            user_id=customer.id,
            status=order_status,
            payment_method=payment_method,
            payment_status=payment_status,
            currency="INR",
            subtotal_minor=58000,
            discount_minor=0,
            delivery_fee_minor=0,
            tax_minor=0,
            total_minor=total_minor,
            wallet_applied_minor=0,
            amount_due_minor=amount_due_minor,
            address_snapshot={
                "recipient_name": "Aarav Sharma",
                "phone": "+919876543210",
                "line1": "Flat 402, Green Valley Apartments",
                "locality": "Indiranagar",
                "city": "Bengaluru",
                "pincode": "560038",
                "delivery_note": "Call at gate before coming up",
            },
        )
        session.add(order)
        session.flush()

        item_a = OrderItem(
            order_id=order.id,
            variant_id=variant_a.id,
            name_snapshot="Organic Sona Masoori Rice",
            sku_snapshot=variant_a.sku,
            unit_snapshot="5 kg bag",
            quantity=1,
            unit_price_minor=45000,
            line_total_minor=45000,
            currency="INR",
        )
        item_b = OrderItem(
            order_id=order.id,
            variant_id=variant_b.id,
            name_snapshot="Toor Dal Unpolished",
            sku_snapshot=variant_b.sku,
            unit_snapshot="1 kg pack",
            quantity=1,
            unit_price_minor=13000,
            line_total_minor=13000,
            currency="INR",
        )
        session.add_all([item_a, item_b])
        session.commit()

        return {
            "admin_id": str(admin.id),
            "admin_email": admin.email,
            "customer_email": customer.email,
            "order_id": str(order.id),
            "order_number": order.order_number,
            "sku_a": variant_a.sku,
            "sku_b": variant_b.sku,
        }


def test_dispatch_message_requires_admin_auth_and_validates_inputs(
    pg_engine: Engine,
    clean_f23_db: None,
) -> None:
    seeded = _seed_order_fixture(pg_engine)
    order_id = seeded["order_id"]

    # 401 when unauthenticated
    anon_client = _make_client(pg_engine)
    resp_401 = anon_client.post(
        f"/api/v1/admin/delivery/orders/{order_id}/dispatch-message",
        headers=CSRF_HEADERS,
    )
    assert resp_401.status_code == 401

    # 403 when authenticated as customer
    customer_client = _login_client(pg_engine, identifier=seeded["customer_email"])
    resp_403 = customer_client.post(
        f"/api/v1/admin/delivery/orders/{order_id}/dispatch-message",
        headers=CSRF_HEADERS,
    )
    assert resp_403.status_code == 403

    # 422 when order_id is not a valid UUID
    admin_client = _login_client(pg_engine, identifier=seeded["admin_email"])
    resp_422 = admin_client.post(
        "/api/v1/admin/delivery/orders/not-a-valid-uuid/dispatch-message",
        headers=CSRF_HEADERS,
    )
    assert resp_422.status_code == 422

    # 404 when order does not exist
    missing_id = str(uuid.uuid4())
    resp_404 = admin_client.post(
        f"/api/v1/admin/delivery/orders/{missing_id}/dispatch-message",
        headers=CSRF_HEADERS,
    )
    assert resp_404.status_code == 404


@pytest.mark.parametrize("bad_status", ["cancelled", "failed"])
def test_dispatch_message_rejects_cancelled_and_failed_orders(
    pg_engine: Engine,
    clean_f23_db: None,
    bad_status: str,
) -> None:
    seeded = _seed_order_fixture(pg_engine, order_status=bad_status)
    admin_client = _login_client(pg_engine, identifier=seeded["admin_email"])

    resp = admin_client.post(
        f"/api/v1/admin/delivery/orders/{seeded['order_id']}/dispatch-message",
        headers=CSRF_HEADERS,
    )
    assert resp.status_code == 409
    assert bad_status in resp.json()["error"]["message"]

    with Session(pg_engine) as session:
        audit_rows = session.scalars(
            select(AuditEvent).where(
                AuditEvent.action == "delivery.dispatch_message_generated",
                AuditEvent.entity_id == seeded["order_id"],
            )
        ).all()
        assert audit_rows == []


def test_dispatch_message_generates_summary_share_url_and_audit_event(
    pg_engine: Engine,
    clean_f23_db: None,
) -> None:
    seeded = _seed_order_fixture(
        pg_engine,
        order_status="packed",
        payment_method="cod",
        payment_status="cod_pending",
        total_minor=58000,
        amount_due_minor=58000,
    )
    admin_client = _login_client(pg_engine, identifier=seeded["admin_email"])

    resp = admin_client.post(
        f"/api/v1/admin/delivery/orders/{seeded['order_id']}/dispatch-message",
        headers=CSRF_HEADERS,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert body["order_id"] == seeded["order_id"]
    assert body["order_number"] == seeded["order_number"]
    assert body["order_status"] == "packed"
    assert body["payment_method"] == "cod"
    assert body["payment_status"] == "cod_pending"
    assert body["currency"] == "INR"
    assert body["total_minor"] == 58000
    assert body["amount_due_minor"] == 58000
    assert body["generated_at"]

    message_text = body["message_text"]
    assert seeded["order_number"] in message_text
    assert "Packed" in message_text
    assert "Aarav Sharma" in message_text
    assert "+919876543210" in message_text
    assert "Flat 402, Green Valley Apartments, Indiranagar" in message_text
    assert "Bengaluru - 560038" in message_text
    assert "Call at gate before coming up" in message_text
    expected_item_a = (
        f"1x Organic Sona Masoori Rice (5 kg bag) [{seeded['sku_a']}] - INR 450.00"
    )
    assert expected_item_a in message_text
    assert f"1x Toor Dal Unpolished (1 kg pack) [{seeded['sku_b']}] - INR 130.00" in message_text
    assert "COD (Cod Pending)" in message_text
    assert "Order Total: INR 580.00" in message_text
    assert "Amount Due: INR 580.00" in message_text

    share_url = body["whatsapp_share_url"]
    assert share_url.startswith("https://wa.me/?text=")
    parsed = urlparse(share_url)
    assert parsed.scheme == "https"
    assert parsed.netloc == "wa.me"
    assert parsed.path == "/"
    query = parse_qs(parsed.query)
    assert query["text"] == [message_text]
    assert unquote(share_url.split("?text=", 1)[1]) == message_text

    with Session(pg_engine) as session:
        audit_event = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "delivery.dispatch_message_generated",
                AuditEvent.entity_type == "order",
                AuditEvent.entity_id == seeded["order_id"],
            )
        )
        assert audit_event is not None
        assert str(audit_event.actor_user_id) == seeded["admin_id"]
        assert audit_event.payload["order_number"] == seeded["order_number"]
        assert audit_event.payload["order_status"] == "packed"
        assert audit_event.payload["payment_method"] == "cod"
        assert audit_event.payload["payment_status"] == "cod_pending"
        assert audit_event.payload["total_minor"] == 58000
        assert audit_event.payload["amount_due_minor"] == 58000
        assert audit_event.payload["item_count"] == 2
        assert "+919876543210" not in str(audit_event.payload)
        assert "Flat 402" not in str(audit_event.payload)


def test_dispatch_message_handles_prepaid_zero_amount_due(
    pg_engine: Engine,
    clean_f23_db: None,
) -> None:
    seeded = _seed_order_fixture(
        pg_engine,
        order_status="out_for_delivery",
        payment_method="upi",
        payment_status="captured",
        total_minor=58000,
        amount_due_minor=0,
    )
    admin_client = _login_client(pg_engine, identifier=seeded["admin_email"])

    resp = admin_client.post(
        f"/api/v1/admin/delivery/orders/{seeded['order_id']}/dispatch-message",
        headers=CSRF_HEADERS,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["amount_due_minor"] == 0
    assert "UPI (Captured)" in body["message_text"]
    assert "Order Total: INR 580.00" in body["message_text"]
    assert "Amount Due: INR 0.00" in body["message_text"]
