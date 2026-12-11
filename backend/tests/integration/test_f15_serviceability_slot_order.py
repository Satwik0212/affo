"""Live PostgreSQL integration tests for F15 order-side PIN serviceability and slot reservation."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, inspect, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_current_user
from app.core.config import get_settings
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
    Order,
    Product,
    ProductVariant,
    ServiceablePincode,
    User,
)
from app.services.checkout import create_checkout_quote
from app.services.orders import expire_stale_reservations
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target

CSRF_HEADERS = {"Origin": "http://localhost:5173"}
IST = ZoneInfo("Asia/Kolkata")


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    """Ensure the isolated test database is at Alembic head and yield an engine."""
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping live PostgreSQL F15 tests."
        )

    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url, pool_size=15, max_overflow=15, pool_pre_ping=True)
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
def session_factory(pg_engine: Engine, clean_db: None) -> sessionmaker[Session]:
    """Return a sessionmaker bound to the clean PostgreSQL test database."""
    return sessionmaker(
        bind=pg_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


def _seed_catalogue_item(
    db: Session,
    *,
    unit_price_minor: int = 25000,
    on_hand: int = 20,
) -> ProductVariant:
    """Seed an active category, product, variant, and inventory balance."""
    suffix = uuid.uuid4().hex[:8]
    category = Category(
        name=f"Category {suffix}",
        slug=f"cat-{suffix}",
        is_active=True,
    )
    db.add(category)
    db.flush()

    product = Product(
        category_id=category.id,
        name=f"Product {suffix}",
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
        price_minor=unit_price_minor,
        currency="INR",
        is_active=True,
    )
    db.add(variant)
    db.flush()

    balance = InventoryBalance(
        variant_id=variant.id,
        on_hand=on_hand,
        reserved=0,
    )
    db.add(balance)
    db.flush()
    return variant


def _seed_user_address_cart(
    db: Session,
    *,
    variant: ProductVariant,
    pincode: str = "560001",
    quantity: int = 2,
) -> tuple[User, Address]:
    """Seed an active customer, saved address, and populated cart for a given variant."""
    user = User(
        name="F15 Tester",
        email=f"f15-{uuid.uuid4().hex[:8]}@example.com",
        phone=f"9{uuid.uuid4().int % 10**9:09d}",
        password_hash=hash_password("F15TestPass!123"),
        role="customer",
        status="active",
    )
    db.add(user)
    db.flush()

    address = Address(
        user_id=user.id,
        recipient_name="F15 Tester",
        phone=user.phone,
        line1="42 Residency Road",
        locality="Ashok Nagar",
        city="Bengaluru",
        pincode=pincode,
        is_default=True,
    )
    db.add(address)
    db.flush()

    cart = Cart(user_id=user.id)
    db.add(cart)
    db.flush()

    db.add(CartItem(cart_id=cart.id, variant_id=variant.id, quantity=quantity))
    db.flush()
    return user, address


def _seed_order_base(
    db: Session,
    *,
    pincode: str = "560001",
    unit_price_minor: int = 25000,
    quantity: int = 2,
    on_hand: int = 20,
) -> tuple[User, Address, ProductVariant]:
    """Seed an active customer, address, catalogue item, inventory, and cart."""
    variant = _seed_catalogue_item(db, unit_price_minor=unit_price_minor, on_hand=on_hand)
    user, address = _seed_user_address_cart(
        db,
        variant=variant,
        pincode=pincode,
        quantity=quantity,
    )
    return user, address, variant


def _seed_pincode(
    db: Session,
    *,
    pincode: str = "560001",
    min_order_minor: int = 10000,
    delivery_fee_minor: int = 4000,
    is_active: bool = True,
) -> ServiceablePincode:
    record = ServiceablePincode(
        pincode=pincode,
        city="Bengaluru",
        state="Karnataka",
        min_order_minor=min_order_minor,
        delivery_fee_minor=delivery_fee_minor,
        is_active=is_active,
    )
    db.add(record)
    db.flush()
    return record


def _seed_slot(
    db: Session,
    *,
    days_ahead: int = 1,
    capacity: int = 5,
    reserved_count: int = 0,
    is_active: bool = True,
    cutoff_time: time = time(18, 0),
    label: str = "Evening Window",
) -> DeliverySlot:
    slot_date = datetime.now(IST).date() + timedelta(days=days_ahead)
    slot = DeliverySlot(
        slot_date=slot_date,
        label=label,
        start_time=time(17, 0),
        end_time=time(20, 0),
        cutoff_time=cutoff_time,
        capacity=capacity,
        reserved_count=reserved_count,
        is_active=is_active,
    )
    db.add(slot)
    db.flush()
    return slot


def _build_client(
    session_factory: sessionmaker[Session],
    *,
    user_id: uuid.UUID,
) -> TestClient:
    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    def _override_current_user() -> User:
        with session_factory() as db:
            user = db.get(User, user_id)
            assert user is not None
            return user

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_current_user] = _override_current_user
    return TestClient(app)


def test_f15_successful_slot_reservation_and_immutable_snapshot(
    session_factory: sessionmaker[Session],
) -> None:
    """Order creation reserves a slot, persists snapshot, and exposes it in OrderDetail."""
    with session_factory() as db:
        user, address, _ = _seed_order_base(db, unit_price_minor=25000, quantity=2)
        _seed_pincode(db, pincode="560001", min_order_minor=10000, delivery_fee_minor=3500)
        slot = _seed_slot(db, capacity=3, label="Morning 8-11")
        db.commit()
        user_id = user.id
        address_id = address.id
        slot_id = slot.id

    client = _build_client(session_factory, user_id=user_id)
    resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(slot_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"idem-{uuid.uuid4().hex}"},
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["status"] == "confirmed"
    assert body["payment_status"] == "cod_pending"
    assert body["delivery_fee"]["amount_minor"] == 3500
    assert body["total"]["amount_minor"] == 53500
    assert body["amount_due"]["amount_minor"] == 53500
    assert body["slot_id"] == str(slot_id)
    assert body["slot_snapshot"]["id"] == str(slot_id)
    assert body["slot_snapshot"]["label"] == "Morning 8-11"
    assert body["slot_snapshot"]["timezone"] == "Asia/Kolkata"

    with session_factory() as db:
        refreshed_slot = db.get(DeliverySlot, slot_id)
        assert refreshed_slot is not None
        assert refreshed_slot.reserved_count == 1
        # Mutate the slot label afterwards; order snapshot must remain immutable.
        refreshed_slot.label = "Renamed Slot"
        db.commit()

    detail_resp = client.get(f"/api/v1/orders/{body['id']}")
    assert detail_resp.status_code == 200, detail_resp.text
    detail = detail_resp.json()
    assert detail["slot_id"] == str(slot_id)
    assert detail["slot_snapshot"]["label"] == "Morning 8-11"


def test_f15_concurrent_orders_respect_final_slot_capacity(
    session_factory: sessionmaker[Session],
) -> None:
    """10 concurrent threads competing for capacity=1 produce exactly 1 success and 9 409s."""
    with session_factory() as db:
        _seed_pincode(db, pincode="560001", min_order_minor=1000, delivery_fee_minor=2500)
        variant = _seed_catalogue_item(db, unit_price_minor=15000, on_hand=100)
        slot = _seed_slot(db, capacity=1, reserved_count=0)
        competitors: list[tuple[uuid.UUID, uuid.UUID]] = []
        for _ in range(10):
            user, address = _seed_user_address_cart(
                db, variant=variant, pincode="560001", quantity=1
            )
            competitors.append((user.id, address.id))
        db.commit()
        slot_id = slot.id

    def _place_order(pair: tuple[uuid.UUID, uuid.UUID]) -> int:
        user_id, address_id = pair
        client = _build_client(session_factory, user_id=user_id)
        resp = client.post(
            "/api/v1/orders",
            json={
                "address_id": str(address_id),
                "slot_id": str(slot_id),
                "payment_method": "cod",
            },
            headers={**CSRF_HEADERS, "Idempotency-Key": f"conc-{uuid.uuid4().hex}"},
        )
        return resp.status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses = list(pool.map(_place_order, competitors))

    assert statuses.count(201) == 1, statuses
    assert statuses.count(409) == 9, statuses

    with session_factory() as db:
        refreshed_slot = db.get(DeliverySlot, slot_id)
        assert refreshed_slot is not None
        assert refreshed_slot.reserved_count == 1
        orders = list(db.scalars(select(Order).where(Order.slot_id == slot_id)))
        assert len(orders) == 1


def test_f15_order_failure_rolls_back_slot_capacity(
    session_factory: sessionmaker[Session],
) -> None:
    """When inventory is insufficient, order creation fails and slot reserved_count is unchanged."""
    with session_factory() as db:
        user, address, _ = _seed_order_base(
            db, unit_price_minor=25000, quantity=5, on_hand=2
        )
        _seed_pincode(db, pincode="560001", min_order_minor=1000, delivery_fee_minor=2500)
        slot = _seed_slot(db, capacity=3, reserved_count=0)
        db.commit()
        user_id, address_id, slot_id = user.id, address.id, slot.id

    client = _build_client(session_factory, user_id=user_id)
    resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(slot_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"fail-{uuid.uuid4().hex}"},
    )
    assert resp.status_code == 409, resp.text

    with session_factory() as db:
        refreshed_slot = db.get(DeliverySlot, slot_id)
        assert refreshed_slot is not None
        assert refreshed_slot.reserved_count == 0


def test_f15_cancellation_and_expiry_release_slot_capacity_once(
    session_factory: sessionmaker[Session],
) -> None:
    """Cancelling an order releases slot capacity once; double cancel does not double release."""
    with session_factory() as db:
        user, address, _ = _seed_order_base(db, unit_price_minor=25000, quantity=1)
        _seed_pincode(db, pincode="560001", min_order_minor=1000, delivery_fee_minor=2000)
        slot = _seed_slot(db, capacity=2, reserved_count=0)
        db.commit()
        user_id, address_id, slot_id = user.id, address.id, slot.id

    client = _build_client(session_factory, user_id=user_id)
    create_resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(slot_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"cancel-{uuid.uuid4().hex}"},
    )
    assert create_resp.status_code == 201, create_resp.text
    order_id = create_resp.json()["id"]

    with session_factory() as db:
        assert db.get(DeliverySlot, slot_id).reserved_count == 1

    cancel_resp = client.post(
        f"/api/v1/orders/{order_id}/cancel",
        json={"reason": "Customer changed plans"},
        headers=CSRF_HEADERS,
    )
    assert cancel_resp.status_code == 200, cancel_resp.text
    assert cancel_resp.json()["status"] == "cancelled"

    with session_factory() as db:
        assert db.get(DeliverySlot, slot_id).reserved_count == 0

    second_cancel = client.post(
        f"/api/v1/orders/{order_id}/cancel",
        json={"reason": "Retry cancel"},
        headers=CSRF_HEADERS,
    )
    assert second_cancel.status_code == 409

    with session_factory() as db:
        assert db.get(DeliverySlot, slot_id).reserved_count == 0


def test_f15_expire_stale_reservations_releases_slot_once(
    session_factory: sessionmaker[Session],
) -> None:
    """Expiring a pending_payment order releases its reserved slot capacity exactly once."""
    with session_factory() as db:
        user, address, _ = _seed_order_base(db, unit_price_minor=20000, quantity=1)
        _seed_pincode(db, pincode="560001", min_order_minor=1000, delivery_fee_minor=2000)
        slot = _seed_slot(db, capacity=2, reserved_count=0)
        db.commit()
        user_id, address_id, slot_id = user.id, address.id, slot.id

    client = _build_client(session_factory, user_id=user_id)
    create_resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(slot_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"exp-{uuid.uuid4().hex}"},
    )
    assert create_resp.status_code == 201
    order_uuid = uuid.UUID(create_resp.json()["id"])

    with session_factory() as db:
        order = db.get(Order, order_uuid)
        assert order is not None
        # Simulate a pending_payment order whose reservation has expired.
        order.status = "pending_payment"
        order.payment_status = "pending"
        db.commit()

    with session_factory() as db:
        expired_count = expire_stale_reservations(
            db,
            now=datetime.now(UTC) + timedelta(hours=2),
            order_id=order_uuid,
            fail_pending_orders=True,
        )
        db.commit()
        assert expired_count == 1

    with session_factory() as db:
        order = db.get(Order, order_uuid)
        slot = db.get(DeliverySlot, slot_id)
        assert order is not None and order.status == "failed"
        assert slot is not None and slot.reserved_count == 0

        # Running expiry again is a no-op and does not double-release.
        second_count = expire_stale_reservations(
            db,
            now=datetime.now(UTC) + timedelta(hours=3),
            order_id=order_uuid,
            fail_pending_orders=True,
        )
        db.commit()
        assert second_count == 0
        assert db.get(DeliverySlot, slot_id).reserved_count == 0


def test_f15_expired_quote_and_slot_mismatch_do_not_reserve_slot(
    session_factory: sessionmaker[Session],
) -> None:
    """Expired quotes (409) and quote/request slot mismatches (422) never reserve slot capacity."""
    with session_factory() as db:
        user, address, _ = _seed_order_base(db, unit_price_minor=25000, quantity=1)
        _seed_pincode(db, pincode="560001", min_order_minor=1000, delivery_fee_minor=2500)
        slot_a = _seed_slot(db, capacity=3, label="Slot A")
        slot_b = _seed_slot(db, capacity=3, label="Slot B")
        quote = create_checkout_quote(
            db,
            user_id=user.id,
            address_id=address.id,
            slot_id=str(slot_a.id),
            now=datetime.now(UTC) - timedelta(hours=1),
        )
        db.commit()
        user_id, address_id = user.id, address.id
        quote_id, slot_a_id, slot_b_id = quote.id, slot_a.id, slot_b.id

    client = _build_client(session_factory, user_id=user_id)
    expired_resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "quote_id": str(quote_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"expq-{uuid.uuid4().hex}"},
    )
    assert expired_resp.status_code == 409

    with session_factory() as db:
        assert db.get(DeliverySlot, slot_a_id).reserved_count == 0
        fresh_quote = create_checkout_quote(
            db,
            user_id=user_id,
            address_id=address_id,
            slot_id=str(slot_a_id),
        )
        db.commit()
        fresh_quote_id = fresh_quote.id

    mismatch_resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "quote_id": str(fresh_quote_id),
            "slot_id": str(slot_b_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"mmq-{uuid.uuid4().hex}"},
    )
    assert mismatch_resp.status_code == 422

    # Inheriting slot_id from quote when omitted on order request succeeds.
    inherit_resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "quote_id": str(fresh_quote_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"inh-{uuid.uuid4().hex}"},
    )
    assert inherit_resp.status_code == 201, inherit_resp.text
    assert inherit_resp.json()["slot_id"] == str(slot_a_id)

    with session_factory() as db:
        assert db.get(DeliverySlot, slot_a_id).reserved_count == 1
        assert db.get(DeliverySlot, slot_b_id).reserved_count == 0


def test_f15_idempotency_replay_and_conflict_with_slot_id(
    session_factory: sessionmaker[Session],
) -> None:
    """Duplicate idempotency replay does not double-reserve; different slot_id raises 409."""
    with session_factory() as db:
        user, address, _ = _seed_order_base(db, unit_price_minor=25000, quantity=1)
        _seed_pincode(db, pincode="560001", min_order_minor=1000, delivery_fee_minor=3000)
        slot_a = _seed_slot(db, capacity=3, label="Slot A")
        slot_b = _seed_slot(db, capacity=3, label="Slot B")
        db.commit()
        user_id, address_id = user.id, address.id
        slot_a_id, slot_b_id = slot_a.id, slot_b.id

    idem_key = f"idem-slot-{uuid.uuid4().hex}"
    client = _build_client(session_factory, user_id=user_id)

    first = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(slot_a_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": idem_key},
    )
    assert first.status_code == 201, first.text

    replay = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(slot_a_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": idem_key},
    )
    assert replay.status_code == 201, replay.text
    assert replay.json()["id"] == first.json()["id"]

    with session_factory() as db:
        assert db.get(DeliverySlot, slot_a_id).reserved_count == 1

    conflict = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(slot_b_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": idem_key},
    )
    assert conflict.status_code == 409


def test_f15_serviceability_min_order_and_authoritative_delivery_fee(
    session_factory: sessionmaker[Session],
) -> None:
    """Enforces active PIN, min_order_minor, and recomputes authoritative delivery_fee_minor."""
    with session_factory() as db:
        user, address, _ = _seed_order_base(
            db, pincode="560002", unit_price_minor=10000, quantity=1
        )
        pin = _seed_pincode(
            db,
            pincode="560002",
            min_order_minor=15000,
            delivery_fee_minor=4500,
            is_active=False,
        )
        db.commit()
        user_id, address_id, pin_id = user.id, address.id, pin.id

    client = _build_client(session_factory, user_id=user_id)

    # Inactive PIN -> 422
    inactive_resp = client.post(
        "/api/v1/orders",
        json={"address_id": str(address_id), "payment_method": "cod"},
        headers={**CSRF_HEADERS, "Idempotency-Key": f"inact-{uuid.uuid4().hex}"},
    )
    assert inactive_resp.status_code == 422

    # Activate PIN but keep min_order_minor > subtotal -> 422
    with session_factory() as db:
        pin = db.get(ServiceablePincode, pin_id)
        assert pin is not None
        pin.is_active = True
        db.commit()

    min_order_resp = client.post(
        "/api/v1/orders",
        json={"address_id": str(address_id), "payment_method": "cod"},
        headers={**CSRF_HEADERS, "Idempotency-Key": f"min-{uuid.uuid4().hex}"},
    )
    assert min_order_resp.status_code == 422

    # Lower min_order_minor, create a quote with 4500 fee, then change authoritative fee to 6000.
    with session_factory() as db:
        pin = db.get(ServiceablePincode, pin_id)
        assert pin is not None
        pin.min_order_minor = 5000
        db.commit()
        quote = create_checkout_quote(db, user_id=user_id, address_id=address_id)
        db.commit()
        assert quote.delivery_fee_minor == 4500
        pin = db.get(ServiceablePincode, pin_id)
        assert pin is not None
        pin.delivery_fee_minor = 6000
        db.commit()
        quote_id = quote.id

    order_resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "quote_id": str(quote_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"auth-{uuid.uuid4().hex}"},
    )
    assert order_resp.status_code == 201, order_resp.text
    order_data = order_resp.json()
    assert order_data["delivery_fee"]["amount_minor"] == 6000
    assert order_data["total"]["amount_minor"] == 16000
    assert order_data["amount_due"]["amount_minor"] == 16000


def test_f15_slot_validation_errors(
    session_factory: sessionmaker[Session],
) -> None:
    """Invalid UUID (422), missing slot (404), inactive slot (409), and passed cutoff (409)."""
    with session_factory() as db:
        user, address, _ = _seed_order_base(db, unit_price_minor=25000, quantity=1)
        _seed_pincode(db, pincode="560001", min_order_minor=1000, delivery_fee_minor=2500)
        inactive_slot = _seed_slot(db, is_active=False, label="Inactive")
        past_slot = _seed_slot(db, days_ahead=-1, is_active=True, label="Past Cutoff")
        db.commit()
        user_id, address_id = user.id, address.id
        inactive_id, past_id = inactive_slot.id, past_slot.id

    client = _build_client(session_factory, user_id=user_id)

    invalid_resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": "not-a-uuid",
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"inv-{uuid.uuid4().hex}"},
    )
    assert invalid_resp.status_code == 422

    missing_resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(uuid.uuid4()),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"miss-{uuid.uuid4().hex}"},
    )
    assert missing_resp.status_code == 404

    inactive_resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(inactive_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"inact-slot-{uuid.uuid4().hex}"},
    )
    assert inactive_resp.status_code == 409

    past_resp = client.post(
        "/api/v1/orders",
        json={
            "address_id": str(address_id),
            "slot_id": str(past_id),
            "payment_method": "cod",
        },
        headers={**CSRF_HEADERS, "Idempotency-Key": f"past-{uuid.uuid4().hex}"},
    )
    assert past_resp.status_code == 409


def test_f15_migration_0009_to_0010_upgrade_and_downgrade(pg_engine: Engine) -> None:
    """Verify Alembic downgrade to 0009 and upgrade back to 0010_order_slot_snapshot."""
    settings = get_settings()
    assert settings.test_database_url is not None
    cfg = _make_alembic_config(db_url=settings.test_database_url)

    try:
        command.downgrade(cfg, "0009_checkout_quote_slot")
        with pg_engine.connect() as conn:
            cols_0009 = {c["name"] for c in inspect(conn).get_columns("orders")}
        assert "slot_id" not in cols_0009
        assert "slot_snapshot" not in cols_0009

        command.upgrade(cfg, "0010_order_slot_snapshot")
        with pg_engine.connect() as conn:
            insp = inspect(conn)
            cols_0010 = {c["name"] for c in insp.get_columns("orders")}
            indexes_0010 = {idx["name"] for idx in insp.get_indexes("orders")}
        assert "slot_id" in cols_0010
        assert "slot_snapshot" in cols_0010
        assert "ix_orders_slot_id" in indexes_0010
    finally:
        command.upgrade(cfg, "head")
