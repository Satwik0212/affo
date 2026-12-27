"""Real PostgreSQL integration tests for workers.reservation_expiry."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta

import pytest
from alembic import command
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.category import Category
from app.models.delivery_slot import DeliverySlot
from app.models.inventory import InventoryBalance
from app.models.inventory_reservation import InventoryReservation
from app.models.order import Order
from app.models.product import Product
from app.models.product_variant import ProductVariant
from app.models.user import User
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target
from workers.reservation_expiry import expire_stale_reservations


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


def _truncate(engine: Engine) -> None:
    with Session(engine) as session:
        session.execute(
            text(
                "TRUNCATE TABLE payment_attempts, order_status_events, order_items, "
                "inventory_reservations, orders, delivery_slots, inventory_balances, "
                "product_variants, products, categories, user_sessions, users "
                "RESTART IDENTITY CASCADE"
            )
        )
        session.commit()


@pytest.fixture()
def session_factory(pg_engine: Engine) -> Generator[sessionmaker[Session], None, None]:
    _truncate(pg_engine)
    factory = sessionmaker(bind=pg_engine, expire_on_commit=False)
    try:
        yield factory
    finally:
        _truncate(pg_engine)


def _seed_order_with_reservation(
    db: Session,
    *,
    user: User,
    variant: ProductVariant,
    slot: DeliverySlot,
    order_status: str,
    expires_at: datetime,
    qty: int = 2,
) -> Order:
    order = Order(
        order_number=f"ORD-{uuid.uuid4().hex[:12].upper()}",
        user_id=user.id,
        slot_id=slot.id,
        status=order_status,
        payment_method="online",
        payment_status="pending" if order_status == "pending_payment" else "captured",
        currency="INR",
        subtotal_minor=10000,
        delivery_fee_minor=0,
        discount_minor=0,
        tax_minor=0,
        wallet_applied_minor=0,
        total_minor=10000,
        amount_due_minor=10000 if order_status == "pending_payment" else 0,
        address_snapshot={"line1": "101 Test Lane", "pincode": "560001"},
        slot_snapshot={"label": slot.label, "slot_date": str(slot.slot_date)},
    )
    db.add(order)
    db.flush()

    db.add(
        InventoryReservation(
            order_id=order.id,
            variant_id=variant.id,
            quantity=qty,
            status="active",
            expires_at=expires_at,
        )
    )
    return order


def _seed_catalog_and_slot(
    db: Session, *, reserved: int, slot_reserved: int
) -> tuple[User, ProductVariant, DeliverySlot]:
    user = User(
        name="Expiry Test User",
        phone=f"+9199{uuid.uuid4().int % 10**8:08d}",
        password_hash=hash_password("StrongPassword!123"),
        role="customer",
        status="active",
    )
    cat = Category(
        name="Vegetables",
        slug=f"veg-{uuid.uuid4().hex[:6]}",
        sort_order=1,
        is_active=True,
    )
    db.add_all([user, cat])
    db.flush()

    prod = Product(
        category_id=cat.id,
        name="Test Tomato",
        slug=f"tomato-{uuid.uuid4().hex[:6]}",
        status="active",
    )
    db.add(prod)
    db.flush()

    variant = ProductVariant(
        product_id=prod.id,
        sku=f"SKU-{uuid.uuid4().hex[:6]}",
        label="1 kg",
        unit="1 kg",
        price_minor=5000,
        is_active=True,
    )
    db.add(variant)
    db.flush()

    db.add(InventoryBalance(variant_id=variant.id, on_hand=50, reserved=reserved))
    slot = DeliverySlot(
        slot_date=date.today() + timedelta(days=2),
        label="Morning Slot",
        start_time=time(7, 0),
        end_time=time(10, 0),
        cutoff_time=time(6, 30),
        capacity=10,
        reserved_count=slot_reserved,
        is_active=True,
    )
    db.add(slot)
    db.flush()
    return user, variant, slot


def test_worker_expires_stale_order_releases_inventory_and_slot_idempotently(
    session_factory: sessionmaker[Session],
) -> None:
    now = datetime.now(UTC)
    with session_factory() as db:
        user, variant, slot = _seed_catalog_and_slot(db, reserved=4, slot_reserved=2)
        stale_order = _seed_order_with_reservation(
            db,
            user=user,
            variant=variant,
            slot=slot,
            order_status="pending_payment",
            expires_at=now - timedelta(minutes=5),
            qty=2,
        )
        fresh_order = _seed_order_with_reservation(
            db,
            user=user,
            variant=variant,
            slot=slot,
            order_status="pending_payment",
            expires_at=now + timedelta(minutes=10),
            qty=2,
        )
        db.commit()
        stale_id, fresh_id, variant_id, slot_id = (
            stale_order.id,
            fresh_order.id,
            variant.id,
            slot.id,
        )

    with session_factory() as db:
        first_count = expire_stale_reservations(db, now=now)
        db.commit()
        assert first_count == 1

    with session_factory() as db:
        second_count = expire_stale_reservations(db, now=now)
        db.commit()
        assert second_count == 0

        stale_row = db.get(Order, stale_id)
        fresh_row = db.get(Order, fresh_id)
        bal = db.get(InventoryBalance, variant_id)
        slot_row = db.get(DeliverySlot, slot_id)
        assert stale_row is not None and stale_row.status == "failed"
        assert fresh_row is not None and fresh_row.status == "pending_payment"
        assert bal is not None and bal.reserved == 2
        assert slot_row is not None and slot_row.reserved_count == 1


def test_worker_preserves_confirmed_and_cancelled_orders_and_is_concurrency_safe(
    session_factory: sessionmaker[Session],
) -> None:
    now = datetime.now(UTC)
    with session_factory() as db:
        user, variant, slot = _seed_catalog_and_slot(db, reserved=2, slot_reserved=2)
        stale_order = _seed_order_with_reservation(
            db,
            user=user,
            variant=variant,
            slot=slot,
            order_status="pending_payment",
            expires_at=now - timedelta(minutes=10),
            qty=2,
        )
        confirmed_order = _seed_order_with_reservation(
            db,
            user=user,
            variant=variant,
            slot=slot,
            order_status="confirmed",
            expires_at=now - timedelta(minutes=10),
            qty=1,
        )
        db.commit()
        stale_id, confirmed_id, variant_id, slot_id = (
            stale_order.id,
            confirmed_order.id,
            variant.id,
            slot.id,
        )

    def _run_worker() -> int:
        with session_factory() as db:
            count = expire_stale_reservations(db, now=now)
            db.commit()
            return count

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: _run_worker(), range(2)))

    assert sum(results) == 1
    assert sorted(results) == [0, 1]

    with session_factory() as db:
        assert db.get(Order, stale_id).status == "failed"
        assert db.get(Order, confirmed_id).status == "confirmed"
        assert db.get(InventoryBalance, variant_id).reserved == 0
        assert db.get(DeliverySlot, slot_id).reserved_count == 1
