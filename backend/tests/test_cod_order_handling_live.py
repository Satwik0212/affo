"""Live PostgreSQL HTTP and concurrency tests for F26 COD order handling."""

import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AuthorizationError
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
def clean_f26_db(pg_engine: Engine) -> Generator[None, None, None]:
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


def _make_client(pg_engine: Engine, cookies: dict[str, str] | None = None) -> TestClient:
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
    client = TestClient(app)
    if cookies:
        client.cookies.update(cookies)
    return client


def _seed_user(
    session: Session,
    *,
    phone: str,
    email: str,
    name: str,
    role: str = "customer",
    status: str = "active",
) -> User:
    user = User(
        name=name,
        phone=phone,
        email=email,
        password_hash=hash_password("StrongPass123!"),
        role=role,
        status=status,
    )
    session.add(user)
    session.flush()
    return user


def _seed_cod_order_fixture(
    pg_engine: Engine,
    *,
    initial_on_hand: int = 5,
    order_qty: int = 2,
) -> dict[str, str]:
    suffix = uuid.uuid4().hex[:8]
    with Session(pg_engine) as session:
        admin = _seed_user(
            session,
            phone=f"+91999{suffix[:7]}",
            email=f"admin-{suffix}@annapurna.test",
            name="Admin User",
            role="admin",
        )
        customer = _seed_user(
            session,
            phone=f"+91988{suffix[:7]}",
            email=f"cust-{suffix}@annapurna.test",
            name="Customer User",
            role="customer",
        )
        address = Address(
            user_id=customer.id,
            recipient_name="Customer User",
            phone=customer.phone,
            line1="42 MG Road",
            locality="Indiranagar",
            city="Bengaluru",
            pincode="560001",
            is_default=True,
        )
        from app.models.serviceability import ServiceablePincode

        if (
            session.scalar(
                select(ServiceablePincode).where(ServiceablePincode.pincode == "560001")
            )
            is None
        ):
            session.add(
                ServiceablePincode(
                    pincode="560001",
                    city="Bengaluru",
                    state="Karnataka",
                    is_active=True,
                    min_order_minor=0,
                    delivery_fee_minor=0,
                )
            )
        session.add(address)

        category = Category(
            name=f"Pickles {suffix}",
            slug=f"pickles-{suffix}",
            is_active=True,
        )
        session.add(category)
        session.flush()

        product = Product(
            category_id=category.id,
            name="Mango Pickle",
            slug=f"mango-pickle-{suffix}",
            status="active",
        )
        session.add(product)
        session.flush()

        variant = ProductVariant(
            product_id=product.id,
            sku=f"SKU-{suffix}",
            label="500g",
            unit="500g",
            price_minor=25000,
            currency="INR",
            is_active=True,
        )
        session.add(variant)
        session.flush()

        balance = InventoryBalance(
            variant_id=variant.id,
            on_hand=initial_on_hand,
            reserved=0,
        )
        session.add(balance)
        session.commit()

        admin_email = admin.email
        customer_email = customer.email
        address_id = str(address.id)
        variant_id = str(variant.id)

    customer_client = _make_client(pg_engine)
    login_resp = customer_client.post(
        "/api/v1/auth/login",
        json={"identifier": customer_email, "password": "StrongPass123!"},
        headers=CSRF_HEADERS,
    )
    assert login_resp.status_code == 200

    cart_resp = customer_client.put(
        f"/api/v1/cart/items/{variant_id}",
        json={"quantity": order_qty},
        headers=CSRF_HEADERS,
    )
    assert cart_resp.status_code == 200

    quote_resp = customer_client.post(
        "/api/v1/checkout/quote",
        json={"address_id": address_id},
        headers=CSRF_HEADERS,
    )
    assert quote_resp.status_code == 200
    quote_id = quote_resp.json()["quote_id"]

    order_resp = customer_client.post(
        "/api/v1/orders",
        json={
            "quote_id": quote_id,
            "address_id": address_id,
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"create-{uuid.uuid4().hex}"},
    )
    assert order_resp.status_code == 201
    order_id = order_resp.json()["id"]

    return {
        "admin_email": admin_email,
        "customer_email": customer_email,
        "order_id": order_id,
        "variant_id": variant_id,
    }


def _login_client(pg_engine: Engine, identifier: str) -> TestClient:
    client = _make_client(pg_engine)
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": identifier, "password": "StrongPass123!"},
        headers=CSRF_HEADERS,
    )
    assert resp.status_code == 200
    return client


def _advance_to_out_for_delivery(admin_client: TestClient, order_id: str) -> None:
    for next_status in ("processing", "packed", "out_for_delivery"):
        resp = admin_client.patch(
            f"/api/v1/admin/orders/{order_id}/status",
            json={"status": next_status, "reason": f"Move to {next_status}"},
            headers=CSRF_HEADERS,
        )
        assert resp.status_code == 200, resp.text


def test_cod_delivery_blocked_while_pending_then_allowed_after_capture(
    pg_engine: Engine,
    clean_f26_db: None,
) -> None:
    seeded = _seed_cod_order_fixture(pg_engine, initial_on_hand=5, order_qty=2)
    admin_client = _login_client(pg_engine, seeded["admin_email"])
    order_id = seeded["order_id"]

    _advance_to_out_for_delivery(admin_client, order_id)

    blocked = admin_client.patch(
        f"/api/v1/admin/orders/{order_id}/status",
        json={"status": "delivered", "reason": "Premature delivery"},
        headers=CSRF_HEADERS,
    )
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "invalid_state_transition"

    captured = admin_client.post(
        f"/api/v1/admin/orders/{order_id}/cod-capture",
        json={"reason": "Cash collected at doorstep"},
        headers={**CSRF_HEADERS, "Idempotency-Key": f"cap-{uuid.uuid4().hex}"},
    )
    assert captured.status_code == 200
    assert captured.json()["payment_status"] == "captured"
    assert captured.json()["status"] == "out_for_delivery"

    delivered = admin_client.patch(
        f"/api/v1/admin/orders/{order_id}/status",
        json={"status": "delivered", "reason": "Handed over to customer"},
        headers=CSRF_HEADERS,
    )
    assert delivered.status_code == 200
    assert delivered.json()["status"] == "delivered"
    assert delivered.json()["payment_status"] == "captured"

    with Session(pg_engine) as session:
        balance = session.scalar(
            select(InventoryBalance).where(
                InventoryBalance.variant_id == uuid.UUID(seeded["variant_id"])
            )
        )
        assert balance is not None
        assert balance.on_hand == 3
        assert balance.reserved == 0

        events = list(
            session.scalars(
                select(OrderStatusEvent).where(
                    OrderStatusEvent.order_id == uuid.UUID(order_id)
                )
            )
        )
        assert any("Cash collected at doorstep" in (ev.reason or "") for ev in events)


def test_cod_refusal_fails_order_releases_inventory_and_blocks_followup(
    pg_engine: Engine,
    clean_f26_db: None,
) -> None:
    seeded = _seed_cod_order_fixture(pg_engine, initial_on_hand=5, order_qty=2)
    admin_client = _login_client(pg_engine, seeded["admin_email"])
    order_id = seeded["order_id"]

    _advance_to_out_for_delivery(admin_client, order_id)

    refused = admin_client.post(
        f"/api/v1/admin/orders/{order_id}/cod-refusal",
        json={"reason": "Customer refused COD cash payment"},
        headers={**CSRF_HEADERS, "Idempotency-Key": f"ref-{uuid.uuid4().hex}"},
    )
    assert refused.status_code == 200
    body = refused.json()
    assert body["status"] == "failed"
    assert body["payment_status"] == "failed"
    assert body["cancellation_reason"] == "Customer refused COD cash payment"

    with Session(pg_engine) as session:
        balance = session.scalar(
            select(InventoryBalance).where(
                InventoryBalance.variant_id == uuid.UUID(seeded["variant_id"])
            )
        )
        assert balance is not None
        assert balance.on_hand == 5
        assert balance.reserved == 0

        reservation = session.scalar(
            select(InventoryReservation).where(
                InventoryReservation.order_id == uuid.UUID(order_id)
            )
        )
        assert reservation is not None
        assert reservation.status == "released"

        attempt = session.scalar(
            select(PaymentAttempt).where(
                PaymentAttempt.order_id == uuid.UUID(order_id)
            )
        )
        assert attempt is not None
        assert attempt.status == "failed"

        events = list(
            session.scalars(
                select(OrderStatusEvent).where(
                    OrderStatusEvent.order_id == uuid.UUID(order_id)
                )
            )
        )
        assert any(
            ev.from_status == "out_for_delivery"
            and ev.to_status == "failed"
            and "Customer refused COD cash payment" in (ev.reason or "")
            for ev in events
        )

    assert (
        admin_client.post(
            f"/api/v1/admin/orders/{order_id}/cod-capture",
            json={"reason": "Late capture"},
            headers={**CSRF_HEADERS, "Idempotency-Key": f"late-{uuid.uuid4().hex}"},
        ).status_code
        == 409
    )
    assert (
        admin_client.patch(
            f"/api/v1/admin/orders/{order_id}/status",
            json={"status": "delivered"},
            headers=CSRF_HEADERS,
        ).status_code
        == 409
    )


def test_cod_idempotency_replay_conflict_and_duplicate_without_key(
    pg_engine: Engine,
    clean_f26_db: None,
) -> None:
    seeded_cap = _seed_cod_order_fixture(pg_engine)
    admin_client = _login_client(pg_engine, seeded_cap["admin_email"])
    cap_key = f"idem-cap-{uuid.uuid4().hex}"

    first_cap = admin_client.post(
        f"/api/v1/admin/orders/{seeded_cap['order_id']}/cod-capture",
        json={"reason": "Collected cash"},
        headers={**CSRF_HEADERS, "Idempotency-Key": cap_key},
    )
    assert first_cap.status_code == 200

    replay_cap = admin_client.post(
        f"/api/v1/admin/orders/{seeded_cap['order_id']}/cod-capture",
        json={"reason": "Collected cash"},
        headers={**CSRF_HEADERS, "Idempotency-Key": cap_key},
    )
    assert replay_cap.status_code == 200
    assert replay_cap.json()["id"] == first_cap.json()["id"]
    assert replay_cap.json()["payment_status"] == "captured"

    conflict_cap = admin_client.post(
        f"/api/v1/admin/orders/{seeded_cap['order_id']}/cod-capture",
        json={"reason": "Different reason"},
        headers={**CSRF_HEADERS, "Idempotency-Key": cap_key},
    )
    assert conflict_cap.status_code == 409
    assert conflict_cap.json()["error"]["code"] == "idempotency_conflict"

    dup_no_key = admin_client.post(
        f"/api/v1/admin/orders/{seeded_cap['order_id']}/cod-capture",
        json={"reason": "Collected cash"},
        headers=CSRF_HEADERS,
    )
    assert dup_no_key.status_code == 409

    seeded_ref = _seed_cod_order_fixture(pg_engine)
    admin_client_ref = _login_client(pg_engine, seeded_ref["admin_email"])
    ref_key = f"idem-ref-{uuid.uuid4().hex}"

    first_ref = admin_client_ref.post(
        f"/api/v1/admin/orders/{seeded_ref['order_id']}/cod-refusal",
        json={"reason": "Door locked"},
        headers={**CSRF_HEADERS, "Idempotency-Key": ref_key},
    )
    assert first_ref.status_code == 200

    replay_ref = admin_client_ref.post(
        f"/api/v1/admin/orders/{seeded_ref['order_id']}/cod-refusal",
        json={"reason": "Door locked"},
        headers={**CSRF_HEADERS, "Idempotency-Key": ref_key},
    )
    assert replay_ref.status_code == 200
    assert replay_ref.json()["status"] == "failed"

    conflict_ref = admin_client_ref.post(
        f"/api/v1/admin/orders/{seeded_ref['order_id']}/cod-refusal",
        json={"reason": "Wrong address"},
        headers={**CSRF_HEADERS, "Idempotency-Key": ref_key},
    )
    assert conflict_ref.status_code == 409
    assert conflict_ref.json()["error"]["code"] == "idempotency_conflict"

    dup_ref_no_key = admin_client_ref.post(
        f"/api/v1/admin/orders/{seeded_ref['order_id']}/cod-refusal",
        json={"reason": "Door locked"},
        headers=CSRF_HEADERS,
    )
    assert dup_ref_no_key.status_code == 409


def test_cod_authorization_and_non_cod_guards(
    pg_engine: Engine,
    clean_f26_db: None,
) -> None:
    seeded = _seed_cod_order_fixture(pg_engine)
    order_id = seeded["order_id"]

    anon = _make_client(pg_engine)
    assert (
        anon.post(
            f"/api/v1/admin/orders/{order_id}/cod-capture",
            headers=CSRF_HEADERS,
        ).status_code
        == 401
    )
    assert (
        anon.post(
            f"/api/v1/admin/orders/{order_id}/cod-refusal",
            headers=CSRF_HEADERS,
        ).status_code
        == 401
    )

    cust_client = _login_client(pg_engine, seeded["customer_email"])
    assert (
        cust_client.post(
            f"/api/v1/admin/orders/{order_id}/cod-capture",
            headers=CSRF_HEADERS,
        ).status_code
        == 403
    )
    assert (
        cust_client.post(
            f"/api/v1/admin/orders/{order_id}/cod-refusal",
            headers=CSRF_HEADERS,
        ).status_code
        == 403
    )

    with Session(pg_engine) as session:
        inactive_admin = _seed_user(
            session,
            phone="+919770000111",
            email="inactive-admin@annapurna.test",
            name="Inactive Admin",
            role="admin",
            status="suspended",
        )
        session.commit()
        with pytest.raises(AuthorizationError):
            payments_service.refuse_cod_payment(
                session,
                order_id=uuid.UUID(order_id),
                actor_user_id=inactive_admin.id,
                reason="Should fail",
            )
        session.rollback()

        order = session.get(Order, uuid.UUID(order_id))
        assert order is not None
        order.payment_method = "upi"
        order.payment_status = "pending"
        session.commit()

    admin_client = _login_client(pg_engine, seeded["admin_email"])
    assert (
        admin_client.post(
            f"/api/v1/admin/orders/{order_id}/cod-capture",
            headers=CSRF_HEADERS,
        ).status_code
        == 409
    )
    assert (
        admin_client.post(
            f"/api/v1/admin/orders/{order_id}/cod-refusal",
            headers=CSRF_HEADERS,
        ).status_code
        == 409
    )


def test_concurrent_cod_capture_refusal_and_delivery(
    pg_engine: Engine,
    clean_f26_db: None,
) -> None:
    seeded1 = _seed_cod_order_fixture(pg_engine, initial_on_hand=5, order_qty=2)
    order1 = seeded1["order_id"]
    admin1 = _login_client(pg_engine, seeded1["admin_email"])
    admin1_cookies = dict(admin1.cookies)

    def _hit_capture() -> int:
        client = _make_client(pg_engine, cookies=admin1_cookies)
        return client.post(
            f"/api/v1/admin/orders/{order1}/cod-capture",
            json={"reason": "Concurrent capture"},
            headers=CSRF_HEADERS,
        ).status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        capture_codes = list(pool.map(lambda _: _hit_capture(), range(4)))
    assert capture_codes.count(200) == 1
    assert capture_codes.count(409) == 3

    with Session(pg_engine) as session:
        bal1 = session.scalar(
            select(InventoryBalance).where(
                InventoryBalance.variant_id == uuid.UUID(seeded1["variant_id"])
            )
        )
        assert bal1 is not None
        assert bal1.on_hand == 3
        assert bal1.reserved == 0

    seeded2 = _seed_cod_order_fixture(pg_engine, initial_on_hand=5, order_qty=2)
    order2 = seeded2["order_id"]
    admin2 = _login_client(pg_engine, seeded2["admin_email"])
    admin2_cookies = dict(admin2.cookies)
    _advance_to_out_for_delivery(admin2, order2)

    def _race_capture_or_refuse(action: str) -> int:
        client = _make_client(pg_engine, cookies=admin2_cookies)
        return client.post(
            f"/api/v1/admin/orders/{order2}/cod-{action}",
            json={"reason": f"Race {action}"},
            headers=CSRF_HEADERS,
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        race_codes = list(pool.map(_race_capture_or_refuse, ["capture", "refusal"]))
    assert sorted(race_codes) == [200, 409]

    with Session(pg_engine) as session:
        ord2 = session.get(Order, uuid.UUID(order2))
        bal2 = session.scalar(
            select(InventoryBalance).where(
                InventoryBalance.variant_id == uuid.UUID(seeded2["variant_id"])
            )
        )
        assert ord2 is not None and bal2 is not None
        if ord2.payment_status == "captured":
            assert bal2.on_hand == 3 and bal2.reserved == 0
        else:
            assert ord2.status == "failed" and ord2.payment_status == "failed"
            assert bal2.on_hand == 5 and bal2.reserved == 0

    seeded3 = _seed_cod_order_fixture(pg_engine, initial_on_hand=5, order_qty=2)
    order3 = seeded3["order_id"]
    admin3 = _login_client(pg_engine, seeded3["admin_email"])
    admin3_cookies = dict(admin3.cookies)
    _advance_to_out_for_delivery(admin3, order3)

    def _race_delivery_or_capture(kind: str) -> int:
        client = _make_client(pg_engine, cookies=admin3_cookies)
        if kind == "capture":
            return client.post(
                f"/api/v1/admin/orders/{order3}/cod-capture",
                json={"reason": "Race capture"},
                headers=CSRF_HEADERS,
            ).status_code
        return client.patch(
            f"/api/v1/admin/orders/{order3}/status",
            json={"status": "delivered", "reason": "Race delivered"},
            headers=CSRF_HEADERS,
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        del_cap_codes = list(pool.map(_race_delivery_or_capture, ["delivered", "capture"]))
    assert 200 in del_cap_codes
    with Session(pg_engine) as session:
        ord3 = session.get(Order, uuid.UUID(order3))
        assert ord3 is not None
        assert ord3.payment_status == "captured"
