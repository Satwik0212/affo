"""Real PostgreSQL integration tests for the Prepay via UPI (upi_qr) payment flow."""

from __future__ import annotations

import hashlib
import hmac
import time as py_time
import uuid
from collections.abc import Generator
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models import (
    Address,
    Cart,
    CartItem,
    Category,
    DeliverySlot,
    InventoryBalance,
    InventoryReservation,
    Order,
    Product,
    ProductVariant,
    ServiceablePincode,
    User,
)
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target

CSRF_HEADERS = {"Origin": "http://localhost:5173"}
IST = ZoneInfo("Asia/Kolkata")
IMAGEKIT_PUBLIC_KEY = "public_test_upi_key"
IMAGEKIT_PRIVATE_KEY = "private_test_upi_secret"
IMAGEKIT_URL_ENDPOINT = "https://ik.imagekit.io/annapurnatest"


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured; skipping UPI QR integration tests.")
    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")
    engine = create_engine(test_db_url, pool_size=10, max_overflow=10, pool_pre_ping=True)
    try:
        yield engine
    finally:
        engine.dispose()


def _truncate_all_tables(engine: Engine) -> None:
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
def session_factory(
    pg_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> Generator[sessionmaker[Session], None, None]:
    rate_limiter.clear()
    monkeypatch.setenv("IMAGEKIT_PUBLIC_KEY", IMAGEKIT_PUBLIC_KEY)
    monkeypatch.setenv("IMAGEKIT_PRIVATE_KEY", IMAGEKIT_PRIVATE_KEY)
    monkeypatch.setenv("IMAGEKIT_URL_ENDPOINT", IMAGEKIT_URL_ENDPOINT)
    get_settings.cache_clear()
    _truncate_all_tables(pg_engine)
    factory = sessionmaker(
        bind=pg_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    try:
        yield factory
    finally:
        _truncate_all_tables(pg_engine)
        rate_limiter.clear()
        get_settings.cache_clear()


def _make_client(session_factory: sessionmaker[Session]) -> TestClient:
    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app)


def _seed_user_and_login(
    session_factory: sessionmaker[Session],
    *,
    role: str = "customer",
    phone_prefix: str = "+9198",
) -> tuple[User, TestClient]:
    phone = f"{phone_prefix}{uuid.uuid4().int % 10**8:08d}"
    email = f"{role}-{uuid.uuid4().hex[:8]}@example.com"
    password = "StrongPassword!123"
    with session_factory() as db:
        user = User(
            name=f"{role.title()} User",
            phone=phone,
            email=email,
            password_hash=hash_password(password),
            role=role,
            status="active",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    client = _make_client(session_factory)
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": phone, "password": password},
        headers=CSRF_HEADERS,
    )
    assert login_res.status_code == 200, login_res.text
    return user, client


def _seed_checkout_world(
    db: Session,
    *,
    on_hand: int = 20,
    slot_capacity: int = 5,
    pincode: str = "560001",
) -> tuple[ProductVariant, DeliverySlot]:
    suffix = uuid.uuid4().hex[:8]
    category = Category(name=f"Cat {suffix}", slug=f"cat-{suffix}", is_active=True)
    db.add(category)
    db.flush()

    product = Product(
        category_id=category.id,
        name=f"Produce {suffix}",
        slug=f"prod-{suffix}",
        status="active",
    )
    db.add(product)
    db.flush()

    variant = ProductVariant(
        product_id=product.id,
        sku=f"SKU-{suffix.upper()}",
        label="500g",
        unit="500g",
        price_minor=25000,
        currency="INR",
        is_active=True,
    )
    db.add(variant)
    db.flush()

    db.add(InventoryBalance(variant_id=variant.id, on_hand=on_hand, reserved=0))

    existing_pin = db.scalar(
        select(ServiceablePincode).where(ServiceablePincode.pincode == pincode)
    )
    if existing_pin is None:
        db.add(
            ServiceablePincode(
                pincode=pincode,
                city="Bengaluru",
                state="Karnataka",
                min_order_minor=1000,
                delivery_fee_minor=2000,
                is_active=True,
            )
        )

    slot = DeliverySlot(
        slot_date=datetime.now(IST).date() + timedelta(days=1),
        label=f"Morning {suffix}",
        start_time=time(7, 0),
        end_time=time(10, 0),
        cutoff_time=time(6, 0),
        capacity=slot_capacity,
        reserved_count=0,
        is_active=True,
    )
    db.add(slot)
    db.flush()
    return variant, slot


def _seed_address_and_cart(
    db: Session,
    *,
    user_id: uuid.UUID,
    variant_id: uuid.UUID,
    quantity: int = 2,
    pincode: str = "560001",
) -> Address:
    address = db.scalar(
        select(Address).where(Address.user_id == user_id, Address.pincode == pincode)
    )
    if address is None:
        has_default = db.scalar(
            select(Address).where(Address.user_id == user_id, Address.is_default.is_(True))
        )
        address = Address(
            user_id=user_id,
            recipient_name="Customer Test",
            phone="9876543210",
            line1="42 Farm Lane",
            locality="Indiranagar",
            city="Bengaluru",
            pincode=pincode,
            is_default=has_default is None,
        )
        db.add(address)

    cart = db.scalar(select(Cart).where(Cart.user_id == user_id))
    if cart is None:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.flush()

    existing_item = db.scalar(
        select(CartItem).where(CartItem.cart_id == cart.id, CartItem.variant_id == variant_id)
    )
    if existing_item is not None:
        existing_item.quantity = quantity
    else:
        db.add(CartItem(cart_id=cart.id, variant_id=variant_id, quantity=quantity))
    db.flush()
    return address


def _configure_upi_qr(admin_client: TestClient) -> dict[str, object]:
    res = admin_client.put(
        "/api/v1/admin/settings/upi-qr",
        json={
            "upi_qr_image_url": f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-qr/store-qr.png",
            "upi_id": "annapurna@upi",
            "upi_payee_name": "Annapurna Farm Fresh",
        },
        headers=CSRF_HEADERS,
    )
    assert res.status_code == 200, res.text
    return res.json()


def _create_upi_order(
    session_factory: sessionmaker[Session],
    customer: User,
    customer_client: TestClient,
    variant_id: uuid.UUID,
    slot_id: uuid.UUID,
    *,
    quantity: int = 2,
) -> dict[str, object]:
    with session_factory() as db:
        address = _seed_address_and_cart(
            db, user_id=customer.id, variant_id=variant_id, quantity=quantity
        )
        db.commit()
        address_id = address.id

    res = customer_client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(slot_id),
            "payment_method": "upi_qr",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"upi-ord-{uuid.uuid4().hex}"},
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_payment_config_initially_disabled_blocks_upi_qr_without_reserving_while_cod_works(
    session_factory: sessionmaker[Session],
) -> None:
    customer, customer_client = _seed_user_and_login(session_factory, role="customer")
    with session_factory() as db:
        variant, slot = _seed_checkout_world(db, on_hand=10, slot_capacity=3)
        address = _seed_address_and_cart(
            db, user_id=customer.id, variant_id=variant.id, quantity=2
        )
        db.commit()
        variant_id, slot_id, address_id = variant.id, slot.id, address.id

    cfg_res = customer_client.get("/api/v1/checkout/payment-config")
    assert cfg_res.status_code == 200
    assert cfg_res.json() == {
        "upi_qr_enabled": False,
        "upi_qr_image_url": None,
        "upi_id": None,
        "upi_payee_name": None,
        "reservation_hold_minutes": 15,
    }

    upi_res = customer_client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(slot_id),
            "payment_method": "upi_qr",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"upi-unconf-{uuid.uuid4().hex}"},
    )
    assert upi_res.status_code == 409
    assert upi_res.json()["error"]["code"] == "upi_qr_not_configured"

    with session_factory() as db:
        bal = db.get(InventoryBalance, variant_id)
        slot_row = db.get(DeliverySlot, slot_id)
        assert bal is not None and bal.reserved == 0
        assert slot_row is not None and slot_row.reserved_count == 0
        assert db.scalar(select(Order)) is None

    cod_res = customer_client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(slot_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"cod-ok-{uuid.uuid4().hex}"},
    )
    assert cod_res.status_code == 201, cod_res.text
    assert cod_res.json()["status"] == "confirmed"
    assert cod_res.json()["payment_status"] == "cod_pending"


def test_admin_media_auth_purposes_and_upi_qr_settings_rbac_validation_lifecycle(
    session_factory: sessionmaker[Session],
) -> None:
    unauth_client = _make_client(session_factory)
    assert unauth_client.get("/api/v1/admin/settings/upi-qr").status_code == 401
    assert (
        unauth_client.put(
            "/api/v1/admin/settings/upi-qr",
            json={"upi_qr_image_url": f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-qr/qr.png"},
            headers=CSRF_HEADERS,
        ).status_code
        == 401
    )
    assert (
        unauth_client.delete("/api/v1/admin/settings/upi-qr", headers=CSRF_HEADERS).status_code
        == 401
    )

    _, cust_client = _seed_user_and_login(session_factory, role="customer")
    assert cust_client.get("/api/v1/admin/settings/upi-qr").status_code == 403
    assert (
        cust_client.put(
            "/api/v1/admin/settings/upi-qr",
            json={"upi_qr_image_url": f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-qr/qr.png"},
            headers=CSRF_HEADERS,
        ).status_code
        == 403
    )
    assert (
        cust_client.delete("/api/v1/admin/settings/upi-qr", headers=CSRF_HEADERS).status_code
        == 403
    )

    _, admin_client = _seed_user_and_login(session_factory, role="admin")

    # Admin media auth supports default product folder and payment_qr folder
    default_auth = admin_client.post(
        "/api/v1/admin/media/imagekit-auth", json={}, headers=CSRF_HEADERS
    )
    assert default_auth.status_code == 200
    assert default_auth.json()["folder"] == "/annapurna/products"

    qr_auth = admin_client.post(
        "/api/v1/admin/media/imagekit-auth",
        json={"purpose": "payment_qr"},
        headers=CSRF_HEADERS,
    )
    assert qr_auth.status_code == 200
    assert qr_auth.json()["folder"] == "/annapurna/payment-qr"

    # Invalid / non-HTTPS / traversal / wrong-origin QR URLs are rejected with 422
    bad_urls = [
        "",
        "http://ik.imagekit.io/annapurnatest/annapurna/payment-qr/qr.png",
        f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-qr/../secret.png",
        "https://evil.example.com/qr.png",
    ]
    for bad_url in bad_urls:
        bad_res = admin_client.put(
            "/api/v1/admin/settings/upi-qr",
            json={"upi_qr_image_url": bad_url},
            headers=CSRF_HEADERS,
        )
        assert bad_res.status_code == 422, f"Expected 422 for {bad_url!r}, got {bad_res.text}"

    # Valid ImageKit URL is persisted and reflected in public checkout payment-config
    qr_url = f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-qr/merchant.png"
    put_res = admin_client.put(
        "/api/v1/admin/settings/upi-qr",
        json={
            "upi_qr_image_url": qr_url,
            "upi_id": "  annapurna@upi  ",
            "upi_payee_name": "  Annapurna Farm Fresh  ",
        },
        headers=CSRF_HEADERS,
    )
    assert put_res.status_code == 200, put_res.text
    put_body = put_res.json()
    assert put_body["upi_qr_enabled"] is True
    assert put_body["upi_qr_image_url"] == qr_url
    assert put_body["upi_id"] == "annapurna@upi"
    assert put_body["upi_payee_name"] == "Annapurna Farm Fresh"

    get_admin = admin_client.get("/api/v1/admin/settings/upi-qr")
    assert get_admin.status_code == 200
    assert get_admin.json()["upi_qr_enabled"] is True
    assert get_admin.json()["upi_qr_image_url"] == qr_url

    public_cfg = unauth_client.get("/api/v1/checkout/payment-config")
    assert public_cfg.status_code == 200
    assert public_cfg.json() == {
        "upi_qr_enabled": True,
        "upi_qr_image_url": qr_url,
        "upi_id": "annapurna@upi",
        "upi_payee_name": "Annapurna Farm Fresh",
        "reservation_hold_minutes": 15,
    }

    # DELETE disables upi_qr again
    del_res = admin_client.delete("/api/v1/admin/settings/upi-qr", headers=CSRF_HEADERS)
    assert del_res.status_code == 200
    assert del_res.json()["upi_qr_enabled"] is False
    assert del_res.json()["upi_qr_image_url"] is None

    public_after = unauth_client.get("/api/v1/checkout/payment-config")
    assert public_after.status_code == 200
    assert public_after.json()["upi_qr_enabled"] is False
    assert public_after.json()["upi_qr_image_url"] is None


def test_upi_qr_order_creation_hold_and_scoped_proof_upload_auth(
    session_factory: sessionmaker[Session],
) -> None:
    _, admin_client = _seed_user_and_login(session_factory, role="admin")
    _configure_upi_qr(admin_client)

    cust1, cust1_client = _seed_user_and_login(session_factory, role="customer")
    cust2, cust2_client = _seed_user_and_login(session_factory, role="customer")

    with session_factory() as db:
        variant, slot = _seed_checkout_world(db, on_hand=15, slot_capacity=4)
        db.commit()
        variant_id, slot_id = variant.id, slot.id

    before_order = datetime.now(UTC)
    order_body = _create_upi_order(
        session_factory, cust1, cust1_client, variant_id, slot_id, quantity=3
    )
    after_order = datetime.now(UTC)

    assert order_body["status"] == "pending_payment"
    assert order_body["payment_status"] == "pending"
    assert order_body["payment_method"] == "upi_qr"
    assert order_body["payment_action"] == {
        "upi_qr_image_url": f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-qr/store-qr.png",
        "upi_id": "annapurna@upi",
        "upi_payee_name": "Annapurna Farm Fresh",
    }
    expires_at = datetime.fromisoformat(str(order_body["reservation_expires_at"]))
    min_exp = before_order + timedelta(minutes=14, seconds=50)
    max_exp = after_order + timedelta(minutes=15, seconds=10)
    assert min_exp <= expires_at <= max_exp

    with session_factory() as db:
        bal = db.get(InventoryBalance, variant_id)
        slot_row = db.get(DeliverySlot, slot_id)
        res_row = db.scalar(
            select(InventoryReservation).where(
                InventoryReservation.order_id == uuid.UUID(str(order_body["id"]))
            )
        )
        assert bal is not None and bal.reserved == 3
        assert slot_row is not None and slot_row.reserved_count == 1
        assert res_row is not None and res_row.status == "active"

    order_id = str(order_body["id"])

    # Ownership check: another customer receives 404
    other_auth = cust2_client.post(
        f"/api/v1/orders/{order_id}/payment-proof/imagekit-auth",
        json={},
        headers=CSRF_HEADERS,
    )
    assert other_auth.status_code == 404

    # Scoped auth for owner returns valid HMAC signature and order-scoped folder
    before_sig = int(py_time.time())
    auth_res = cust1_client.post(
        f"/api/v1/orders/{order_id}/payment-proof/imagekit-auth",
        json={},
        headers=CSRF_HEADERS,
    )
    after_sig = int(py_time.time())
    assert auth_res.status_code == 200, auth_res.text
    auth_body = auth_res.json()
    assert auth_body["folder"] == f"/annapurna/payment-proofs/{order_id}"
    assert auth_body["public_key"] == IMAGEKIT_PUBLIC_KEY
    assert auth_body["url_endpoint"] == IMAGEKIT_URL_ENDPOINT
    assert before_sig + 295 <= auth_body["expire"] <= after_sig + 305
    expected_sig = hmac.new(
        IMAGEKIT_PRIVATE_KEY.encode(),
        f"{auth_body['token']}{auth_body['expire']}".encode(),
        hashlib.sha1,
    ).hexdigest()
    assert auth_body["signature"] == expected_sig

    # COD order is rejected with 409
    with session_factory() as db:
        addr2 = _seed_address_and_cart(
            db, user_id=cust2.id, variant_id=variant_id, quantity=1
        )
        db.commit()
        addr2_id = addr2.id
    cod_res = cust2_client.post(
        "/api/v1/orders",
        json={"address_id": str(addr2_id), "slot_id": str(slot_id), "payment_method": "cod"},
        headers={**CSRF_HEADERS, "Idempotency-Key": f"cod-auth-{uuid.uuid4().hex}"},
    )
    assert cod_res.status_code == 201
    cod_auth = cust2_client.post(
        f"/api/v1/orders/{cod_res.json()['id']}/payment-proof/imagekit-auth",
        json={},
        headers=CSRF_HEADERS,
    )
    assert cod_auth.status_code == 409

    # Proof already submitted -> auth rejected with 409 proof_already_submitted
    submit_res = cust1_client.post(
        f"/api/v1/orders/{order_id}/payment-proof",
        json={"upi_utr": "412345678901"},
        headers=CSRF_HEADERS,
    )
    assert submit_res.status_code == 200
    after_proof_auth = cust1_client.post(
        f"/api/v1/orders/{order_id}/payment-proof/imagekit-auth",
        json={},
        headers=CSRF_HEADERS,
    )
    assert after_proof_auth.status_code == 409
    assert after_proof_auth.json()["error"]["code"] == "proof_already_submitted"

    # Expired upi_qr order -> auth rejected with 409 reservation_expired
    expired_order = _create_upi_order(
        session_factory, cust1, cust1_client, variant_id, slot_id, quantity=1
    )
    with session_factory() as db:
        row = db.get(Order, uuid.UUID(str(expired_order["id"])))
        assert row is not None
        row.reservation_expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()

    exp_auth = cust1_client.post(
        f"/api/v1/orders/{expired_order['id']}/payment-proof/imagekit-auth",
        json={},
        headers=CSRF_HEADERS,
    )
    assert exp_auth.status_code == 409
    assert exp_auth.json()["error"]["code"] == "reservation_expired"


@pytest.mark.parametrize(
    "bad_payload",
    [
        {},
        {"upi_utr": "   ", "upi_screenshot_url": "   "},
        {"upi_utr": "12345678901"},
        {"upi_utr": "1234567890123"},
        {"upi_utr": "12345678901a"},
        {
            "upi_screenshot_url": (
                "http://ik.imagekit.io/annapurnatest/annapurna/payment-proofs/x/a.webp"
            )
        },
        {
            "upi_screenshot_url": (
                f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-proofs/other-order/a.webp"
            )
        },
        {"upi_screenshot_url": f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-proofs/x/../a.webp"},
    ],
)
def test_customer_proof_submission_rejects_invalid_payloads(
    session_factory: sessionmaker[Session],
    bad_payload: dict[str, object],
) -> None:
    _, admin_client = _seed_user_and_login(session_factory, role="admin")
    _configure_upi_qr(admin_client)
    customer, customer_client = _seed_user_and_login(session_factory, role="customer")
    with session_factory() as db:
        variant, slot = _seed_checkout_world(db)
        db.commit()
        variant_id, slot_id = variant.id, slot.id

    order = _create_upi_order(session_factory, customer, customer_client, variant_id, slot_id)
    res = customer_client.post(
        f"/api/v1/orders/{order['id']}/payment-proof",
        json=bad_payload,
        headers=CSRF_HEADERS,
    )
    assert res.status_code == 422, res.text


def test_customer_proof_submission_accepts_screenshot_utr_and_both_and_blocks_duplicates(
    session_factory: sessionmaker[Session],
) -> None:
    _, admin_client = _seed_user_and_login(session_factory, role="admin")
    _configure_upi_qr(admin_client)
    customer, customer_client = _seed_user_and_login(session_factory, role="customer")
    with session_factory() as db:
        variant, slot = _seed_checkout_world(db, on_hand=30, slot_capacity=10)
        db.commit()
        variant_id, slot_id = variant.id, slot.id

    # 1. Screenshot-only
    ord_shot = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=1
    )
    shot_url = f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-proofs/{ord_shot['id']}/proof-1.webp"
    res_shot = customer_client.post(
        f"/api/v1/orders/{ord_shot['id']}/payment-proof",
        json={"upi_screenshot_url": shot_url},
        headers=CSRF_HEADERS,
    )
    assert res_shot.status_code == 200, res_shot.text
    body_shot = res_shot.json()
    assert body_shot["upi_screenshot_url"] == shot_url
    assert body_shot["upi_utr"] is None
    assert body_shot["proof_submitted_at"] is not None

    # Duplicate submission rejected
    dup_res = customer_client.post(
        f"/api/v1/orders/{ord_shot['id']}/payment-proof",
        json={"upi_utr": "412345678901"},
        headers=CSRF_HEADERS,
    )
    assert dup_res.status_code == 409
    assert dup_res.json()["error"]["code"] == "proof_already_submitted"

    # 2. 12-digit UTR-only
    ord_utr = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=1
    )
    res_utr = customer_client.post(
        f"/api/v1/orders/{ord_utr['id']}/payment-proof",
        json={"upi_utr": " 412345678902 "},
        headers=CSRF_HEADERS,
    )
    assert res_utr.status_code == 200, res_utr.text
    body_utr = res_utr.json()
    assert body_utr["upi_utr"] == "412345678902"
    assert body_utr["upi_screenshot_url"] is None
    assert body_utr["proof_submitted_at"] is not None

    # 3. Both screenshot + UTR
    ord_both = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=1
    )
    both_url = f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-proofs/{ord_both['id']}/proof-both.webp"
    res_both = customer_client.post(
        f"/api/v1/orders/{ord_both['id']}/payment-proof",
        json={"upi_utr": "412345678903", "upi_screenshot_url": both_url},
        headers=CSRF_HEADERS,
    )
    assert res_both.status_code == 200, res_both.text
    body_both = res_both.json()
    assert body_both["upi_utr"] == "412345678903"
    assert body_both["upi_screenshot_url"] == both_url
    assert body_both["proof_submitted_at"] is not None
    assert body_both["payment_action"]["upi_utr"] == "412345678903"
    assert body_both["payment_action"]["upi_screenshot_url"] == both_url


def test_admin_upi_confirm_reject_status_guard_and_customer_cancel(
    session_factory: sessionmaker[Session],
) -> None:
    _, admin_client = _seed_user_and_login(session_factory, role="admin")
    _configure_upi_qr(admin_client)
    customer, customer_client = _seed_user_and_login(session_factory, role="customer")
    with session_factory() as db:
        variant, slot = _seed_checkout_world(db, on_hand=20, slot_capacity=10)
        db.commit()
        variant_id, slot_id = variant.id, slot.id

    # 1. Generic PATCH status="confirmed" on unpaid upi_qr order is rejected (409)
    ord_confirm = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=2
    )
    bypass_res = admin_client.patch(
        f"/api/v1/admin/orders/{ord_confirm['id']}/status",
        json={"status": "confirmed"},
        headers=CSRF_HEADERS,
    )
    assert bypass_res.status_code == 409
    assert bypass_res.json()["error"]["code"] == "invalid_state_transition"

    # Submit proof and age reservation past 15 minutes; admin upi-confirm still succeeds
    proof_res = customer_client.post(
        f"/api/v1/orders/{ord_confirm['id']}/payment-proof",
        json={"upi_utr": "555566667777"},
        headers=CSRF_HEADERS,
    )
    assert proof_res.status_code == 200
    with session_factory() as db:
        row = db.get(Order, uuid.UUID(str(ord_confirm["id"])))
        assert row is not None
        row.reservation_expires_at = datetime.now(UTC) - timedelta(minutes=20)
        db.commit()

    confirm_res = admin_client.post(
        f"/api/v1/admin/orders/{ord_confirm['id']}/upi-confirm",
        json={"reason": "Verified UTR in bank"},
        headers={**CSRF_HEADERS, "Idempotency-Key": f"confirm-{uuid.uuid4().hex}"},
    )
    assert confirm_res.status_code == 200, confirm_res.text
    assert confirm_res.json()["status"] == "confirmed"
    assert confirm_res.json()["payment_status"] == "captured"

    with session_factory() as db:
        res_row = db.scalar(
            select(InventoryReservation).where(
                InventoryReservation.order_id == uuid.UUID(str(ord_confirm["id"]))
            )
        )
        bal = db.get(InventoryBalance, variant_id)
        assert res_row is not None and res_row.status == "captured"
        assert bal is not None and bal.on_hand == 18 and bal.reserved == 0

    # 2. Expired order WITHOUT proof cannot be confirmed (409 reservation_expired)
    ord_exp = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=2
    )
    with session_factory() as db:
        row = db.get(Order, uuid.UUID(str(ord_exp["id"])))
        assert row is not None
        row.reservation_expires_at = datetime.now(UTC) - timedelta(minutes=5)
        db.commit()

    exp_confirm = admin_client.post(
        f"/api/v1/admin/orders/{ord_exp['id']}/upi-confirm",
        json={},
        headers=CSRF_HEADERS,
    )
    assert exp_confirm.status_code == 409
    assert exp_confirm.json()["error"]["code"] == "reservation_expired"

    # 3. Admin upi-reject cancels order, sets payment_status=failed, and releases stock & slot
    with session_factory() as db:
        bal_before = db.get(InventoryBalance, variant_id)
        slot_before = db.get(DeliverySlot, slot_id)
        assert bal_before is not None and bal_before.reserved == 2
        assert slot_before is not None and slot_before.reserved_count == 2

    reject_res = admin_client.post(
        f"/api/v1/admin/orders/{ord_exp['id']}/upi-reject",
        json={},
        headers={**CSRF_HEADERS, "Idempotency-Key": f"reject-{uuid.uuid4().hex}"},
    )
    assert reject_res.status_code == 200, reject_res.text
    reject_body = reject_res.json()
    assert reject_body["status"] == "cancelled"
    assert reject_body["payment_status"] == "failed"
    assert reject_body["cancellation_reason"]

    with session_factory() as db:
        bal_after = db.get(InventoryBalance, variant_id)
        slot_after = db.get(DeliverySlot, slot_id)
        assert bal_after is not None and bal_after.reserved == 0
        assert slot_after is not None and slot_after.reserved_count == 1

    # 4. Customer POST /orders/{id}/cancel on unpaid upi_qr transitions payment_status="failed"
    ord_cancel = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=3
    )
    cancel_res = customer_client.post(
        f"/api/v1/orders/{ord_cancel['id']}/cancel",
        json={"reason": "Paid by mistake"},
        headers=CSRF_HEADERS,
    )
    assert cancel_res.status_code == 200, cancel_res.text
    assert cancel_res.json()["status"] == "cancelled"
    assert cancel_res.json()["payment_status"] == "failed"

    with session_factory() as db:
        bal_final = db.get(InventoryBalance, variant_id)
        slot_final = db.get(DeliverySlot, slot_id)
        assert bal_final is not None and bal_final.reserved == 0
        assert slot_final is not None and slot_final.reserved_count == 1
