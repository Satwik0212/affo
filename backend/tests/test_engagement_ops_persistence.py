"""PostgreSQL persistence, constraint, and uniqueness tests for S6 engagement/ops schema."""

from __future__ import annotations

import uuid
from collections.abc import Generator

import pytest
from alembic import command
from sqlalchemy import Engine, create_engine, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import (
    AuditEvent,
    Category,
    ContactRequest,
    Coupon,
    Notification,
    Product,
    Referral,
    ReferralCode,
    Review,
    User,
    Wallet,
    WalletTransaction,
)
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    """Ensure the isolated test database is at Alembic head and yield an engine."""
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping PostgreSQL persistence tests."
        )

    assert_distinct_test_database_target(test_db_url, settings.database_url)

    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def db_session(pg_engine: Engine) -> Generator[Session, None, None]:
    """Provide a savepoint-isolated session rolled back cleanly after each test."""
    with pg_engine.connect() as connection:
        outer_tx = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer_tx.rollback()


def _create_user(session: Session, *, name: str = "S6 User") -> User:
    user = User(
        name=name,
        phone=f"+9196{uuid.uuid4().int % 100_000_000:08d}",
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaA",
    )
    session.add(user)
    session.flush()
    return user


def _create_product(session: Session) -> Product:
    category = Category(name="Produce", slug=f"cat-{uuid.uuid4().hex[:8]}")
    session.add(category)
    session.flush()
    product = Product(
        category_id=category.id,
        name="Organic Tomatoes",
        slug=f"prod-{uuid.uuid4().hex[:8]}",
        status="active",
    )
    session.add(product)
    session.flush()
    return product


def test_0006_migration_upgrade_downgrade_reversible(pg_engine: Engine) -> None:
    """Verify 0006_engagement_ops_schema can downgrade to 0005 and upgrade back to head."""
    settings = get_settings()
    cfg = _make_alembic_config(db_url=settings.test_database_url)

    command.downgrade(cfg, "0005_checkout_orders_payments_schema")
    inspector = inspect(pg_engine)
    tables_after_downgrade = set(inspector.get_table_names())
    assert "reviews" not in tables_after_downgrade
    assert "wallets" not in tables_after_downgrade
    assert "wallet_transactions" not in tables_after_downgrade
    assert "referral_codes" not in tables_after_downgrade
    assert "referrals" not in tables_after_downgrade
    assert "coupons" not in tables_after_downgrade
    assert "notifications" not in tables_after_downgrade
    assert "audit_events" not in tables_after_downgrade
    assert "contact_requests" not in tables_after_downgrade

    command.upgrade(cfg, "0006_engagement_ops_schema")
    try:
        inspector = inspect(pg_engine)
        tables_after_upgrade = set(inspector.get_table_names())
        assert {
            "reviews",
            "wallets",
            "wallet_transactions",
            "referral_codes",
            "referrals",
            "coupons",
            "notifications",
            "audit_events",
            "contact_requests",
        }.issubset(tables_after_upgrade)
    finally:
        command.upgrade(cfg, "head")


def test_review_persistence_and_constraints(db_session: Session) -> None:
    user = _create_user(db_session)
    product = _create_product(db_session)

    review = Review(
        product_id=product.id,
        user_id=user.id,
        author_name=user.name,
        rating=5,
        comment="Fresh and crisp!",
    )
    db_session.add(review)
    db_session.flush()
    assert review.status == "published"

    # Uniqueness: one review per (product_id, user_id)
    dup = Review(
        product_id=product.id,
        user_id=user.id,
        author_name=user.name,
        rating=4,
        comment="Second review",
    )
    db_session.add(dup)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_review_rating_bounds(db_session: Session) -> None:
    user = _create_user(db_session)
    product = _create_product(db_session)

    bad_review = Review(
        product_id=product.id,
        user_id=user.id,
        author_name=user.name,
        rating=6,
        comment="Out of range",
    )
    db_session.add(bad_review)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_wallet_and_transaction_persistence(db_session: Session) -> None:
    user = _create_user(db_session)
    wallet = Wallet(user_id=user.id, balance_minor=5000)
    db_session.add(wallet)
    db_session.flush()

    tx = WalletTransaction(
        wallet_id=wallet.id,
        type="credit",
        amount_minor=5000,
        reason="Referral bonus",
    )
    db_session.add(tx)
    db_session.flush()

    loaded = db_session.scalar(select(Wallet).where(Wallet.id == wallet.id))
    assert loaded is not None
    assert loaded.balance_minor == 5000
    assert len(loaded.transactions) == 1

    # Negative balance rejected
    wallet.balance_minor = -1
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_referral_code_and_referral_constraints(db_session: Session) -> None:
    referrer = _create_user(db_session, name="Referrer")
    referred = _create_user(db_session, name="Referred")

    code = ReferralCode(user_id=referrer.id, code=f"REF-{uuid.uuid4().hex[:6].upper()}")
    db_session.add(code)
    db_session.flush()

    ref = Referral(
        referrer_user_id=referrer.id,
        referred_user_id=referred.id,
        referred_name=referred.name,
        status="qualified",
        reward_minor=10000,
    )
    db_session.add(ref)
    db_session.flush()

    # Self-referral rejected
    self_ref = Referral(
        referrer_user_id=referrer.id,
        referred_user_id=referrer.id,
        referred_name="Self",
    )
    db_session.add(self_ref)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_coupon_uniqueness_and_constraints(db_session: Session) -> None:
    code_str = f"FRESH-{uuid.uuid4().hex[:6].upper()}"
    coupon = Coupon(
        code=code_str,
        discount_type="percentage",
        discount_value=10,
        min_order_minor=50000,
    )
    db_session.add(coupon)
    db_session.flush()

    dup = Coupon(
        code=code_str,
        discount_type="fixed",
        discount_value=1000,
    )
    db_session.add(dup)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_notification_audit_event_and_contact_request_persistence(db_session: Session) -> None:
    user = _create_user(db_session)

    notif = Notification(
        user_id=user.id,
        channel="in_app",
        title="Order Confirmed",
        body="Your farm box is scheduled.",
    )
    audit = AuditEvent(
        actor_user_id=user.id,
        action="coupon.created",
        entity_type="coupon",
        entity_id="c-123",
        payload={"code": "FRESH10"},
    )
    contact = ContactRequest(
        user_id=user.id,
        name="Asha",
        contact="asha@example.com",
        message="Question about delivery",
    )
    db_session.add_all([notif, audit, contact])
    db_session.flush()

    assert notif.is_read is False
    assert audit.payload == {"code": "FRESH10"}
    assert contact.status == "open"
