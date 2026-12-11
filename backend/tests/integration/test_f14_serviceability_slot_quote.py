"""Live PostgreSQL integration tests for F14 quote-side PIN serviceability and slot validation."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, inspect, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.core.errors import ConflictError
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models import (
    Address,
    Cart,
    CartItem,
    Category,
    CheckoutQuote,
    DeliverySlot,
    InventoryBalance,
    Product,
    ProductVariant,
    ServiceablePincode,
    User,
)
from app.services.checkout import create_checkout_quote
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
            "TEST_DATABASE_URL is not configured; skipping live PostgreSQL F14 tests."
        )

    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url, pool_size=10, max_overflow=10, pool_pre_ping=True)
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


def _seed_checkout_base(
    db: Session,
    *,
    pincode: str = "560001",
    unit_price_minor: int = 25000,
    quantity: int = 2,
) -> tuple[User, Address, ProductVariant]:
    """Seed an active customer, saved address, active catalogue item, inventory, and cart."""
    user = User(
        name="F14 Tester",
        email=f"f14-{uuid.uuid4().hex[:8]}@example.com",
        phone=f"9{uuid.uuid4().int % 10**9:09d}",
        password_hash=hash_password("F14TestPass!123"),
        role="customer",
        status="active",
    )
    db.add(user)
    db.flush()

    address = Address(
        user_id=user.id,
        recipient_name="F14 Tester",
        phone="9876543210",
        line1="100 MG Road",
        locality="Indiranagar",
        city="Bengaluru",
        pincode=pincode,
        is_default=True,
    )
    db.add(address)

    category = Category(
        name="Grains",
        slug=f"grains-{uuid.uuid4().hex[:8]}",
        is_active=True,
    )
    db.add(category)
    db.flush()

    product = Product(
        category_id=category.id,
        name="Organic Toor Dal",
        slug=f"organic-toor-dal-{uuid.uuid4().hex[:8]}",
        status="active",
    )
    db.add(product)
    db.flush()

    variant = ProductVariant(
        product_id=product.id,
        sku=f"SKU-{uuid.uuid4().hex[:8].upper()}",
        label="1 kg",
        unit="kg",
        price_minor=unit_price_minor,
        currency="INR",
        is_active=True,
    )
    db.add(variant)
    db.flush()

    balance = InventoryBalance(
        variant_id=variant.id,
        on_hand=50,
        reserved=0,
    )
    db.add(balance)

    cart = Cart(user_id=user.id)
    db.add(cart)
    db.flush()

    cart_item = CartItem(
        cart_id=cart.id,
        variant_id=variant.id,
        quantity=quantity,
    )
    db.add(cart_item)
    db.commit()
    return user, address, variant


def _make_client(session_factory: sessionmaker[Session], user: User) -> TestClient:
    """Create a FastAPI TestClient authenticated as the given user against PostgreSQL."""
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


def test_quote_rejects_unconfigured_pincode(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as db:
        user, address, _ = _seed_checkout_base(db, pincode="560099")

    with _make_client(session_factory, user) as client:
        resp = client.post(
            "/api/v1/checkout/quote",
            json={"address_id": str(address.id)},
            headers=CSRF_HEADERS,
        )

    assert resp.status_code == 422
    error = resp.json()["error"]
    assert "560099" in error["message"]
    assert error["fields"][0]["field"] == "address_id"


def test_quote_rejects_inactive_pincode(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as db:
        user, address, _ = _seed_checkout_base(db, pincode="560002")
        db.add(
            ServiceablePincode(
                pincode="560002",
                city="Bengaluru",
                state="Karnataka",
                is_active=False,
                min_order_minor=0,
                delivery_fee_minor=2500,
            )
        )
        db.commit()

    with _make_client(session_factory, user) as client:
        resp = client.post(
            "/api/v1/checkout/quote",
            json={"address_id": str(address.id)},
            headers=CSRF_HEADERS,
        )

    assert resp.status_code == 422
    error = resp.json()["error"]
    assert "560002" in error["message"]
    assert error["fields"][0]["field"] == "address_id"


def test_quote_rejects_below_minimum_order(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as db:
        user, address, _ = _seed_checkout_base(
            db,
            pincode="560003",
            unit_price_minor=15000,
            quantity=1,
        )
        db.add(
            ServiceablePincode(
                pincode="560003",
                city="Bengaluru",
                state="Karnataka",
                is_active=True,
                min_order_minor=30000,
                delivery_fee_minor=4000,
            )
        )
        db.commit()

    with _make_client(session_factory, user) as client:
        resp = client.post(
            "/api/v1/checkout/quote",
            json={"address_id": str(address.id)},
            headers=CSRF_HEADERS,
        )

    assert resp.status_code == 422
    error = resp.json()["error"]
    assert "30000" in error["message"]
    assert error["fields"][0]["field"] == "address_id"


def test_quote_applies_authoritative_delivery_fee_minor_and_slot_snapshot(
    session_factory: sessionmaker[Session],
) -> None:
    future_date = datetime.now(IST).date() + timedelta(days=1)
    with session_factory() as db:
        user, address, _ = _seed_checkout_base(
            db,
            pincode="560001",
            unit_price_minor=25000,
            quantity=2,
        )
        db.add(
            ServiceablePincode(
                pincode="560001",
                city="Bengaluru",
                state="Karnataka",
                is_active=True,
                min_order_minor=30000,
                delivery_fee_minor=4900,
            )
        )
        slot = DeliverySlot(
            slot_date=future_date,
            label="Morning 8 AM - 11 AM",
            start_time=time(8, 0),
            end_time=time(11, 0),
            cutoff_time=time(7, 0),
            capacity=10,
            reserved_count=2,
            is_active=True,
        )
        db.add(slot)
        db.commit()
        slot_id = slot.id

    with _make_client(session_factory, user) as client:
        resp = client.post(
            "/api/v1/checkout/quote",
            json={
                "address_id": str(address.id),
                "slot_id": str(slot_id),
            },
            headers=CSRF_HEADERS,
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["subtotal"] == {"amount_minor": 50000, "currency": "INR"}
    assert body["delivery_fee"] == {"amount_minor": 4900, "currency": "INR"}
    assert body["total"] == {"amount_minor": 54900, "currency": "INR"}
    assert body["amount_due"] == {"amount_minor": 54900, "currency": "INR"}
    assert body["slot_id"] == str(slot_id)
    assert body["slot_snapshot"] == {
        "id": str(slot_id),
        "slot_date": future_date.isoformat(),
        "label": "Morning 8 AM - 11 AM",
        "start_time": "08:00:00",
        "end_time": "11:00:00",
        "cutoff_time": "07:00:00",
        "timezone": "Asia/Kolkata",
    }

    with session_factory() as verify_db:
        persisted_quote = verify_db.get(CheckoutQuote, uuid.UUID(body["quote_id"]))
        assert persisted_quote is not None
        assert persisted_quote.slot_id == slot_id
        assert persisted_quote.slot_snapshot == body["slot_snapshot"]
        assert persisted_quote.delivery_fee_minor == 4900
        assert persisted_quote.total_minor == 54900
        assert persisted_quote.amount_due_minor == 54900

        # Quote is advisory: reserved_count must NOT be incremented.
        persisted_slot = verify_db.get(DeliverySlot, slot_id)
        assert persisted_slot is not None
        assert persisted_slot.reserved_count == 2


def test_quote_rejects_inactive_full_expired_invalid_and_missing_slots(
    session_factory: sessionmaker[Session],
) -> None:
    future_date = datetime.now(IST).date() + timedelta(days=1)
    past_date = datetime.now(IST).date() - timedelta(days=1)

    with session_factory() as db:
        user, address, _ = _seed_checkout_base(db, pincode="560004")
        db.add(
            ServiceablePincode(
                pincode="560004",
                city="Bengaluru",
                state="Karnataka",
                is_active=True,
                min_order_minor=0,
                delivery_fee_minor=0,
            )
        )
        inactive_slot = DeliverySlot(
            slot_date=future_date,
            label="Inactive Slot",
            start_time=time(9, 0),
            end_time=time(12, 0),
            cutoff_time=time(8, 0),
            capacity=5,
            reserved_count=0,
            is_active=False,
        )
        full_slot = DeliverySlot(
            slot_date=future_date,
            label="Full Slot",
            start_time=time(12, 0),
            end_time=time(15, 0),
            cutoff_time=time(11, 0),
            capacity=3,
            reserved_count=3,
            is_active=True,
        )
        expired_slot = DeliverySlot(
            slot_date=past_date,
            label="Past Date Slot",
            start_time=time(15, 0),
            end_time=time(18, 0),
            cutoff_time=time(14, 0),
            capacity=5,
            reserved_count=0,
            is_active=True,
        )
        same_day_slot = DeliverySlot(
            slot_date=date(2026, 12, 11),
            label="Same Day Cutoff Slot",
            start_time=time(16, 0),
            end_time=time(19, 0),
            cutoff_time=time(14, 0),
            capacity=5,
            reserved_count=0,
            is_active=True,
        )
        db.add_all([inactive_slot, full_slot, expired_slot, same_day_slot])
        db.commit()
        inactive_id = inactive_slot.id
        full_id = full_slot.id
        expired_id = expired_slot.id
        same_day_id = same_day_slot.id

    with _make_client(session_factory, user) as client:
        # Invalid UUID -> 422
        r_invalid = client.post(
            "/api/v1/checkout/quote",
            json={"address_id": str(address.id), "slot_id": "not-a-uuid"},
            headers=CSRF_HEADERS,
        )
        assert r_invalid.status_code == 422
        assert r_invalid.json()["error"]["fields"][0]["field"] == "slot_id"

        # Non-existent UUID -> 404
        r_missing = client.post(
            "/api/v1/checkout/quote",
            json={"address_id": str(address.id), "slot_id": str(uuid.uuid4())},
            headers=CSRF_HEADERS,
        )
        assert r_missing.status_code == 404

        # Inactive slot -> 409
        r_inactive = client.post(
            "/api/v1/checkout/quote",
            json={"address_id": str(address.id), "slot_id": str(inactive_id)},
            headers=CSRF_HEADERS,
        )
        assert r_inactive.status_code == 409
        assert "active" in r_inactive.json()["error"]["message"].lower()

        # Full slot -> 409
        r_full = client.post(
            "/api/v1/checkout/quote",
            json={"address_id": str(address.id), "slot_id": str(full_id)},
            headers=CSRF_HEADERS,
        )
        assert r_full.status_code == 409
        assert "full" in r_full.json()["error"]["message"].lower()

        # Expired date slot -> 409
        r_expired = client.post(
            "/api/v1/checkout/quote",
            json={"address_id": str(address.id), "slot_id": str(expired_id)},
            headers=CSRF_HEADERS,
        )
        assert r_expired.status_code == 409
        assert "cutoff" in r_expired.json()["error"]["message"].lower()

    # Deterministic same-day Asia/Kolkata cutoff check at exactly 14:00 IST (08:30 UTC)
    with session_factory() as db:
        cutoff_utc = datetime(2026, 12, 11, 8, 30, tzinfo=UTC)
        with pytest.raises(ConflictError, match="cutoff"):
            create_checkout_quote(
                db,
                user_id=user.id,
                address_id=address.id,
                slot_id=str(same_day_id),
                now=cutoff_utc,
            )


def test_quote_rejects_unsupported_fields_without_silent_dropping(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as db:
        user, address, _ = _seed_checkout_base(db, pincode="560005")
        db.add(
            ServiceablePincode(
                pincode="560005",
                city="Bengaluru",
                state="Karnataka",
                is_active=True,
                min_order_minor=0,
                delivery_fee_minor=1500,
            )
        )
        db.commit()

    with _make_client(session_factory, user) as client:
        resp = client.post(
            "/api/v1/checkout/quote",
            json={
                "address_id": str(address.id),
                "coupon_code": "SAVE50",
                "wallet_amount_minor": 1000,
            },
            headers=CSRF_HEADERS,
        )

    assert resp.status_code == 422
    rejected_fields = {item["field"] for item in resp.json()["error"]["fields"]}
    assert rejected_fields == {"coupon_code", "wallet_amount_minor"}


def test_quote_idempotency_replay_and_conflict(
    session_factory: sessionmaker[Session],
) -> None:
    future_date = datetime.now(IST).date() + timedelta(days=2)
    with session_factory() as db:
        user, address, _ = _seed_checkout_base(db, pincode="560006")
        db.add(
            ServiceablePincode(
                pincode="560006",
                city="Bengaluru",
                state="Karnataka",
                is_active=True,
                min_order_minor=0,
                delivery_fee_minor=3500,
            )
        )
        slot_a = DeliverySlot(
            slot_date=future_date,
            label="Evening 5 PM - 8 PM",
            start_time=time(17, 0),
            end_time=time(20, 0),
            cutoff_time=time(15, 0),
            capacity=10,
            reserved_count=0,
            is_active=True,
        )
        slot_b = DeliverySlot(
            slot_date=future_date,
            label="Night 8 PM - 10 PM",
            start_time=time(20, 0),
            end_time=time(22, 0),
            cutoff_time=time(18, 0),
            capacity=10,
            reserved_count=0,
            is_active=True,
        )
        db.add_all([slot_a, slot_b])
        db.commit()
        slot_a_id = slot_a.id
        slot_b_id = slot_b.id

    headers = {**CSRF_HEADERS, "Idempotency-Key": f"idem-{uuid.uuid4().hex}"}
    with _make_client(session_factory, user) as client:
        first = client.post(
            "/api/v1/checkout/quote",
            json={"address_id": str(address.id), "slot_id": str(slot_a_id)},
            headers=headers,
        )
        assert first.status_code == 200

        replay = client.post(
            "/api/v1/checkout/quote",
            json={"address_id": str(address.id), "slot_id": str(slot_a_id)},
            headers=headers,
        )
        assert replay.status_code == 200
        assert replay.json() == first.json()

        conflict = client.post(
            "/api/v1/checkout/quote",
            json={"address_id": str(address.id), "slot_id": str(slot_b_id)},
            headers=headers,
        )
        assert conflict.status_code == 409


def test_concurrent_quote_requests_preserve_slot_capacity_and_idempotency(
    session_factory: sessionmaker[Session],
) -> None:
    future_date = datetime.now(IST).date() + timedelta(days=3)
    with session_factory() as db:
        user, address, _ = _seed_checkout_base(db, pincode="560007")
        db.add(
            ServiceablePincode(
                pincode="560007",
                city="Bengaluru",
                state="Karnataka",
                is_active=True,
                min_order_minor=0,
                delivery_fee_minor=2000,
            )
        )
        slot = DeliverySlot(
            slot_date=future_date,
            label="Concurrent Slot",
            start_time=time(10, 0),
            end_time=time(13, 0),
            cutoff_time=time(9, 0),
            capacity=1,
            reserved_count=0,
            is_active=True,
        )
        db.add(slot)
        db.commit()
        slot_id = slot.id

    def _call_quote(idx: int) -> tuple[int, dict]:
        with _make_client(session_factory, user) as client:
            res = client.post(
                "/api/v1/checkout/quote",
                json={"address_id": str(address.id), "slot_id": str(slot_id)},
                headers={**CSRF_HEADERS, "Idempotency-Key": f"concurrent-{idx}"},
            )
            return res.status_code, res.json()

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(_call_quote, range(4)))

    assert all(status == 200 for status, _ in results)
    assert all(body["slot_id"] == str(slot_id) for _, body in results)

    with session_factory() as verify_db:
        persisted_slot = verify_db.get(DeliverySlot, slot_id)
        assert persisted_slot is not None
        assert persisted_slot.reserved_count == 0
        quotes = list(
            verify_db.scalars(
                select(CheckoutQuote).where(CheckoutQuote.user_id == user.id)
            ).all()
        )
        assert len(quotes) == 4


def test_migration_0008_to_0009_upgrade_downgrade_upgrade_cycle(
    pg_engine: Engine,
) -> None:
    settings = get_settings()
    assert settings.test_database_url is not None
    cfg = _make_alembic_config(db_url=settings.test_database_url)

    command.downgrade(cfg, "0008_delivery_slots")
    downgraded_cols = {
        col["name"] for col in inspect(pg_engine).get_columns("checkout_quotes")
    }
    assert "slot_id" not in downgraded_cols
    assert "slot_snapshot" not in downgraded_cols

    command.upgrade(cfg, "0009_checkout_quote_slot")
    upgraded_cols = {
        col["name"] for col in inspect(pg_engine).get_columns("checkout_quotes")
    }
    upgraded_indexes = {
        idx["name"] for idx in inspect(pg_engine).get_indexes("checkout_quotes")
    }
    assert "slot_id" in upgraded_cols
    assert "slot_snapshot" in upgraded_cols
    assert "ix_checkout_quotes_slot_id" in upgraded_indexes
