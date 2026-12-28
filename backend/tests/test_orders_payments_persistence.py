"""PostgreSQL persistence, constraint, and ORM metadata tests for S5 schema."""

import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from sqlalchemy import (
    CheckConstraint,
    Engine,
    ForeignKeyConstraint,
    PrimaryKeyConstraint,
    UniqueConstraint,
    create_engine,
    select,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.base import Base
from app.models import (
    Address,
    Category,
    CheckoutQuote,
    CheckoutQuoteItem,
    IdempotencyRecord,
    InventoryReservation,
    Order,
    OrderItem,
    OrderStatusEvent,
    PaymentAttempt,
    PaymentEvent,
    Product,
    ProductVariant,
    User,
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


def _create_user(session: Session, *, role: str = "customer") -> User:
    user = User(
        name="S5 Persistence User",
        phone=f"+9195{uuid.uuid4().int % 100_000_000:08d}",
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaA",
        role=role,
    )
    session.add(user)
    session.commit()
    return user


def _create_address(session: Session, *, user_id: uuid.UUID) -> Address:
    address = Address(
        user_id=user_id,
        recipient_name="S5 Recipient",
        phone="+919500000001",
        line1="100 Farm Lane",
        locality="Koramangala",
        city="Bengaluru",
        pincode="560034",
        is_default=True,
    )
    session.add(address)
    session.commit()
    return address


def _create_variant(session: Session) -> ProductVariant:
    category = Category(name="Grains", slug=f"cat-{uuid.uuid4().hex[:8]}")
    session.add(category)
    session.flush()
    product = Product(
        category_id=category.id,
        name="Organic Millets",
        slug=f"prod-{uuid.uuid4().hex[:8]}",
        status="active",
    )
    session.add(product)
    session.flush()
    variant = ProductVariant(
        product_id=product.id,
        sku=f"SKU-{uuid.uuid4().hex[:8].upper()}",
        label="1 kg Pack",
        unit=f"1kg-{uuid.uuid4().hex[:4]}",
        price_minor=18000,
    )
    session.add(variant)
    session.commit()
    return variant


def _create_order(
    session: Session,
    *,
    user_id: uuid.UUID,
    quote_id: uuid.UUID | None = None,
    order_number: str | None = None,
) -> Order:
    order = Order(
        order_number=order_number or f"ORD-{uuid.uuid4().hex[:10].upper()}",
        user_id=user_id,
        quote_id=quote_id,
        payment_method="upi",
        subtotal_minor=18000,
        total_minor=18000,
        amount_due_minor=18000,
        address_snapshot={"city": "Bengaluru", "pincode": "560034"},
    )
    session.add(order)
    session.commit()
    return order


# ---------------------------------------------------------------------------
# 1. ORM Metadata, Exclusions, Naming Conventions & Identifier Lengths
# ---------------------------------------------------------------------------


def test_s5_orm_metadata_scope_exclusions_and_naming_conventions() -> None:
    s5_tables = {
        "checkout_quotes",
        "checkout_quote_items",
        "orders",
        "order_items",
        "order_status_events",
        "inventory_reservations",
        "payment_attempts",
        "payment_events",
        "idempotency_records",
    }
    assert s5_tables.issubset(Base.metadata.tables.keys())

    for excluded_table in (
        "refunds",
        "delivery_zones",
        "wallet",
        "otp_challenges",
        "payments",
        "inventory",
    ):
        assert excluded_table not in Base.metadata.tables

    assert "slot_snapshot" in Order.__table__.columns
    for append_only_model in (
        CheckoutQuote,
        CheckoutQuoteItem,
        OrderItem,
        OrderStatusEvent,
        PaymentEvent,
        IdempotencyRecord,
    ):
        assert "updated_at" not in append_only_model.__table__.columns
        assert not hasattr(append_only_model, "updated_at")

    expected_pks = {
        "checkout_quotes": "pk_checkout_quotes",
        "checkout_quote_items": "pk_checkout_quote_items",
        "orders": "pk_orders",
        "order_items": "pk_order_items",
        "order_status_events": "pk_order_status_events",
        "inventory_reservations": "pk_inventory_reservations",
        "payment_attempts": "pk_payment_attempts",
        "payment_events": "pk_payment_events",
        "idempotency_records": "pk_idempotency_records",
    }
    expected_fk_ondelete = {
        "checkout_quotes": {
            "fk_checkout_quotes_user_id_users": "CASCADE",
            "fk_checkout_quotes_address_id_addresses": "RESTRICT",
            "fk_checkout_quotes_slot_id_delivery_slots": "RESTRICT",
        },
        "checkout_quote_items": {
            "fk_checkout_quote_items_quote_id_checkout_quotes": "CASCADE",
            "fk_checkout_quote_items_variant_id_product_variants": "RESTRICT",
        },
        "orders": {
            "fk_orders_user_id_users": "RESTRICT",
            "fk_orders_quote_id_checkout_quotes": "SET NULL",
            "fk_orders_slot_id_delivery_slots": "RESTRICT",
        },
        "order_items": {
            "fk_order_items_order_id_orders": "CASCADE",
            "fk_order_items_variant_id_product_variants": "RESTRICT",
        },
        "order_status_events": {
            "fk_order_status_events_order_id_orders": "CASCADE",
            "fk_order_status_events_actor_user_id_users": "RESTRICT",
        },
        "inventory_reservations": {
            "fk_inventory_reservations_order_id_orders": "RESTRICT",
            "fk_inventory_reservations_variant_id_product_variants": "RESTRICT",
        },
        "payment_attempts": {
            "fk_payment_attempts_order_id_orders": "RESTRICT",
        },
        "payment_events": {
            "fk_payment_events_payment_attempt_id_payment_attempts": "SET NULL",
        },
        "idempotency_records": {
            "fk_idempotency_records_user_id_users": "CASCADE",
        },
    }
    expected_uqs = {
        "checkout_quotes": set(),
        "checkout_quote_items": {"uq_checkout_quote_items_quote_id_variant_id"},
        "orders": {"uq_orders_order_number"},
        "order_items": set(),
        "order_status_events": set(),
        "inventory_reservations": set(),
        "payment_attempts": set(),
        "payment_events": {"uq_payment_events_provider_provider_event_id"},
        "idempotency_records": {"uq_idempotency_records_user_id_scope_idempotency_key"},
    }
    expected_cks = {
        "checkout_quotes": {
            "ck_checkout_quotes_currency_iso_upper",
            "ck_checkout_quotes_subtotal_minor_non_negative",
            "ck_checkout_quotes_discount_minor_non_negative",
            "ck_checkout_quotes_delivery_fee_minor_non_negative",
            "ck_checkout_quotes_tax_minor_non_negative",
            "ck_checkout_quotes_total_minor_non_negative",
            "ck_checkout_quotes_wallet_applied_minor_non_negative",
            "ck_checkout_quotes_amount_due_minor_non_negative",
            "ck_checkout_quotes_issues_array",
        },
        "checkout_quote_items": {
            "ck_checkout_quote_items_name_snapshot_non_empty",
            "ck_checkout_quote_items_quantity_positive",
            "ck_checkout_quote_items_unit_price_minor_non_negative",
            "ck_checkout_quote_items_line_total_minor_non_negative",
            "ck_checkout_quote_items_currency_iso_upper",
        },
        "orders": {
            "ck_orders_order_number_non_empty",
            "ck_orders_status_valid",
            "ck_orders_payment_status_valid",
            "ck_orders_payment_method_non_empty",
            "ck_orders_currency_iso_upper",
            "ck_orders_subtotal_minor_non_negative",
            "ck_orders_discount_minor_non_negative",
            "ck_orders_delivery_fee_minor_non_negative",
            "ck_orders_tax_minor_non_negative",
            "ck_orders_total_minor_non_negative",
            "ck_orders_wallet_applied_minor_non_negative",
            "ck_orders_amount_due_minor_non_negative",
            "ck_orders_address_snapshot_object",
            "ck_orders_cancellation_reason_non_empty",
            "ck_orders_upi_utr_12_digits",
            "ck_orders_upi_screenshot_url_https",
            "ck_orders_proof_requires_utr_or_screenshot",
        },
        "order_items": {
            "ck_order_items_name_snapshot_non_empty",
            "ck_order_items_sku_snapshot_non_empty",
            "ck_order_items_unit_snapshot_non_empty",
            "ck_order_items_quantity_positive",
            "ck_order_items_unit_price_minor_non_negative",
            "ck_order_items_line_total_minor_non_negative",
            "ck_order_items_currency_iso_upper",
        },
        "order_status_events": {
            "ck_order_status_events_from_status_valid",
            "ck_order_status_events_to_status_valid",
            "ck_order_status_events_reason_non_empty",
        },
        "inventory_reservations": {
            "ck_inventory_reservations_quantity_positive",
            "ck_inventory_reservations_status_valid",
        },
        "payment_attempts": {
            "ck_payment_attempts_provider_non_empty",
            "ck_payment_attempts_provider_order_id_non_empty",
            "ck_payment_attempts_payment_method_non_empty",
            "ck_payment_attempts_amount_minor_non_negative",
            "ck_payment_attempts_currency_iso_upper",
            "ck_payment_attempts_status_valid",
        },
        "payment_events": {
            "ck_payment_events_provider_non_empty",
            "ck_payment_events_provider_event_id_non_empty",
            "ck_payment_events_event_type_non_empty",
        },
        "idempotency_records": {
            "ck_idempotency_records_scope_non_empty",
            "ck_idempotency_records_idempotency_key_non_empty",
            "ck_idempotency_records_request_hash_non_empty",
            "ck_idempotency_records_response_status_valid",
        },
    }
    expected_indexes = {
        "checkout_quotes": {
            "ix_checkout_quotes_user_id_created_at",
            "ix_checkout_quotes_expires_at",
            "ix_checkout_quotes_address_id",
            "ix_checkout_quotes_slot_id",
        },
        "checkout_quote_items": {"ix_checkout_quote_items_variant_id"},
        "orders": {
            "ix_orders_user_id_created_at_id",
            "ix_orders_status_created_at_id",
            "ix_orders_quote_id",
            "ix_orders_slot_id",
            "ix_orders_pending_payment_expiry",
        },
        "order_items": {"ix_order_items_order_id", "ix_order_items_variant_id"},
        "order_status_events": {
            "ix_order_status_events_order_id_created_at_id",
            "ix_order_status_events_actor_user_id",
        },
        "inventory_reservations": {
            "uq_inventory_reservations_order_variant",
            "ix_inventory_reservations_status_expires_at",
            "ix_inventory_reservations_variant_id",
        },
        "payment_attempts": {
            "uq_payment_attempts_provider_provider_order_id",
            "ix_payment_attempts_order_id_created_at",
            "ix_payment_attempts_status_created_at",
        },
        "payment_events": {
            "ix_payment_events_payment_attempt_id",
            "ix_payment_events_processed_at",
        },
        "idempotency_records": {"ix_idempotency_records_expires_at"},
    }

    for table_name in expected_pks:
        table = Base.metadata.tables[table_name]
        pks = [c.name for c in table.constraints if isinstance(c, PrimaryKeyConstraint)]
        fk_constraints = [c for c in table.constraints if isinstance(c, ForeignKeyConstraint)]
        fks = {c.name for c in fk_constraints}
        uqs = {c.name for c in table.constraints if isinstance(c, UniqueConstraint)}
        cks = {c.name for c in table.constraints if isinstance(c, CheckConstraint)}
        ixs = {ix.name for ix in table.indexes}

        assert pks == [expected_pks[table_name]]
        assert fks == set(expected_fk_ondelete[table_name].keys())
        assert uqs == expected_uqs[table_name]
        assert cks == expected_cks[table_name]
        assert ixs == expected_indexes[table_name]

        for fk_constraint in fk_constraints:
            assert fk_constraint.name is not None
            assert fk_constraint.ondelete == expected_fk_ondelete[table_name][fk_constraint.name]

        for ck_name in cks:
            assert ck_name is not None
            assert not ck_name.startswith(f"ck_{table_name}_ck_")

        for identifier in [*pks, *fks, *uqs, *cks, *ixs]:
            assert identifier is not None
            assert len(identifier) <= 63

    res_ix = {ix.name: ix for ix in InventoryReservation.__table__.indexes}[
        "uq_inventory_reservations_order_variant"
    ]
    assert res_ix.unique is True
    assert res_ix.dialect_options["postgresql"].get("where") is not None

    pay_ix = {ix.name: ix for ix in PaymentAttempt.__table__.indexes}[
        "uq_payment_attempts_provider_provider_order_id"
    ]
    assert pay_ix.unique is True
    assert pay_ix.dialect_options["postgresql"].get("where") is not None


# ---------------------------------------------------------------------------
# 2. Checkout Quotes & Quote Items Constraints and ON DELETE Rules
# ---------------------------------------------------------------------------


def test_checkout_quote_constraints_and_on_delete_rules(db_session: Session) -> None:
    user = _create_user(session=db_session)
    address = _create_address(session=db_session, user_id=user.id)
    variant = _create_variant(session=db_session)
    expires_at = datetime.now(UTC) + timedelta(minutes=10)

    quote = CheckoutQuote(
        user_id=user.id,
        address_id=address.id,
        subtotal_minor=18000,
        total_minor=18000,
        amount_due_minor=18000,
        expires_at=expires_at,
    )
    db_session.add(quote)
    db_session.commit()

    assert quote.currency == "INR"
    assert quote.discount_minor == 0
    assert quote.delivery_fee_minor == 0
    assert quote.tax_minor == 0
    assert quote.wallet_applied_minor == 0
    assert quote.issues == []
    assert quote.created_at is not None

    # Invalid currency, negative minor fields, or non-array issues rejected.
    bad_quote_cases = [
        {"currency": "inr"},
        {"currency": "IN"},
        {"subtotal_minor": -1},
        {"discount_minor": -1},
        {"delivery_fee_minor": -1},
        {"tax_minor": -1},
        {"total_minor": -1},
        {"wallet_applied_minor": -1},
        {"amount_due_minor": -1},
        {"issues": {"msg": "not an array"}},
        {"issues": "not an array"},
    ]
    for overrides in bad_quote_cases:
        kwargs = {
            "user_id": user.id,
            "address_id": address.id,
            "subtotal_minor": 100,
            "total_minor": 100,
            "amount_due_minor": 100,
            "expires_at": expires_at,
        }
        kwargs.update(overrides)
        db_session.add(CheckoutQuote(**kwargs))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    # Quote item constraints: unique (quote_id, variant_id), quantity >= 1, non-empty name.
    q_item = CheckoutQuoteItem(
        quote_id=quote.id,
        variant_id=variant.id,
        name_snapshot="Organic Millets - 1 kg Pack",
        quantity=2,
        unit_price_minor=18000,
        line_total_minor=36000,
    )
    db_session.add(q_item)
    db_session.commit()

    db_session.add(
        CheckoutQuoteItem(
            quote_id=quote.id,
            variant_id=variant.id,
            name_snapshot="Duplicate Variant",
            quantity=1,
            unit_price_minor=18000,
            line_total_minor=18000,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    v2 = _create_variant(session=db_session)
    for bad_item_kwargs in (
        {"name_snapshot": ""},
        {"name_snapshot": "   "},
        {"quantity": 0},
        {"unit_price_minor": -1},
        {"line_total_minor": -1},
        {"currency": "usd"},
    ):
        params = {
            "quote_id": quote.id,
            "variant_id": v2.id,
            "name_snapshot": "Valid Item",
            "quantity": 1,
            "unit_price_minor": 100,
            "line_total_minor": 100,
        }
        params.update(bad_item_kwargs)
        db_session.add(CheckoutQuoteItem(**params))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    # ON DELETE RESTRICT from product_variants to checkout_quote_items.
    db_session.delete(variant)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # ON DELETE RESTRICT from addresses to checkout_quotes.
    db_session.delete(address)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # ON DELETE CASCADE from checkout_quotes -> checkout_quote_items.
    quote_id = quote.id
    db_session.delete(quote)
    db_session.commit()
    db_session.expire_all()
    assert (
        db_session.scalars(
            select(CheckoutQuoteItem.id).where(CheckoutQuoteItem.quote_id == quote_id)
        ).all()
        == []
    )

    # ON DELETE CASCADE from users -> checkout_quotes.
    quote2 = CheckoutQuote(
        user_id=user.id,
        address_id=address.id,
        subtotal_minor=100,
        total_minor=100,
        amount_due_minor=100,
        expires_at=expires_at,
    )
    db_session.add(quote2)
    db_session.commit()
    user_id = user.id
    db_session.delete(user)
    db_session.commit()
    db_session.expire_all()
    assert (
        db_session.scalars(select(CheckoutQuote.id).where(CheckoutQuote.user_id == user_id)).all()
        == []
    )


# ---------------------------------------------------------------------------
# 3. Orders, Order Items & Order Status Events Constraints and ON DELETE Rules
# ---------------------------------------------------------------------------


def test_orders_order_items_and_events_constraints(db_session: Session) -> None:
    user = _create_user(session=db_session)
    actor = _create_user(session=db_session, role="admin")
    address = _create_address(session=db_session, user_id=user.id)
    variant = _create_variant(session=db_session)

    quote = CheckoutQuote(
        user_id=user.id,
        address_id=address.id,
        subtotal_minor=18000,
        total_minor=18000,
        amount_due_minor=18000,
        expires_at=datetime.now(UTC) + timedelta(minutes=10),
    )
    db_session.add(quote)
    db_session.commit()

    order = _create_order(
        db_session,
        user_id=user.id,
        quote_id=quote.id,
        order_number="ORD-20261205-UNIQUE01",
    )
    assert order.status == "pending_payment"
    assert order.payment_status == "pending"
    assert order.currency == "INR"
    assert order.cancellation_reason is None

    # Duplicate order_number rejected.
    db_session.add(
        Order(
            order_number="ORD-20261205-UNIQUE01",
            user_id=user.id,
            payment_method="upi",
            subtotal_minor=100,
            total_minor=100,
            amount_due_minor=100,
            address_snapshot={"city": "Bengaluru"},
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Invalid statuses, amounts, currency, blank strings, and non-object address_snapshot.
    bad_order_cases = [
        {"order_number": "   "},
        {"status": "shipped"},
        {"payment_status": "settled"},
        {"payment_method": "  "},
        {"currency": "inr"},
        {"subtotal_minor": -1},
        {"discount_minor": -1},
        {"delivery_fee_minor": -1},
        {"tax_minor": -1},
        {"total_minor": -1},
        {"wallet_applied_minor": -1},
        {"amount_due_minor": -1},
        {"address_snapshot": ["array-not-object"]},
        {"cancellation_reason": ""},
        {"cancellation_reason": "   "},
    ]
    for overrides in bad_order_cases:
        params = {
            "order_number": f"ORD-{uuid.uuid4().hex[:10].upper()}",
            "user_id": user.id,
            "payment_method": "upi",
            "subtotal_minor": 100,
            "total_minor": 100,
            "amount_due_minor": 100,
            "address_snapshot": {"city": "Bengaluru"},
        }
        params.update(overrides)
        db_session.add(Order(**params))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    # ON DELETE SET NULL from checkout_quotes -> orders.quote_id.
    db_session.delete(quote)
    db_session.commit()
    db_session.expire(order)
    assert order.quote_id is None

    # OrderItem constraints & ON DELETE RESTRICT from variant.
    order_item = OrderItem(
        order_id=order.id,
        variant_id=variant.id,
        name_snapshot="Organic Millets",
        sku_snapshot="SKU-MILLET-1",
        unit_snapshot="1kg",
        quantity=2,
        unit_price_minor=18000,
        line_total_minor=36000,
    )
    db_session.add(order_item)
    db_session.commit()

    for bad_oi in (
        {"name_snapshot": "  "},
        {"sku_snapshot": ""},
        {"unit_snapshot": "  "},
        {"quantity": 0},
        {"unit_price_minor": -1},
        {"line_total_minor": -1},
        {"currency": "123"},
    ):
        params = {
            "order_id": order.id,
            "variant_id": variant.id,
            "name_snapshot": "Name",
            "sku_snapshot": "SKU",
            "unit_snapshot": "1kg",
            "quantity": 1,
            "unit_price_minor": 100,
            "line_total_minor": 100,
        }
        params.update(bad_oi)
        db_session.add(OrderItem(**params))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    # OrderStatusEvent constraints & ON DELETE RESTRICT from users.
    event = OrderStatusEvent(
        order_id=order.id,
        from_status=None,
        to_status="pending_payment",
        reason="Order placed",
        actor_user_id=actor.id,
    )
    db_session.add(event)
    db_session.commit()

    for bad_evt in (
        {"from_status": "bogus", "to_status": "confirmed"},
        {"from_status": "pending_payment", "to_status": "bogus"},
        {"from_status": "pending_payment", "to_status": "confirmed", "reason": "   "},
    ):
        db_session.add(OrderStatusEvent(order_id=order.id, **bad_evt))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    # ON DELETE RESTRICT from users to orders and order_status_events.actor_user_id.
    db_session.delete(user)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    db_session.delete(actor)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # ON DELETE RESTRICT from product_variants to order_items.
    db_session.delete(variant)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # ON DELETE CASCADE from orders -> order_items and order_status_events.
    order_id = order.id
    db_session.delete(order)
    db_session.commit()
    db_session.expire_all()
    assert (
        db_session.scalars(select(OrderItem.id).where(OrderItem.order_id == order_id)).all() == []
    )
    assert (
        db_session.scalars(
            select(OrderStatusEvent.id).where(OrderStatusEvent.order_id == order_id)
        ).all()
        == []
    )


# ---------------------------------------------------------------------------
# 4. Inventory Reservations Partial Unique Index & Constraints
# ---------------------------------------------------------------------------


def test_inventory_reservations_partial_unique_and_constraints(db_session: Session) -> None:
    user = _create_user(session=db_session)
    variant = _create_variant(session=db_session)
    order = _create_order(db_session, user_id=user.id)
    expires_at = datetime.now(UTC) + timedelta(minutes=15)

    # Historical expired and released rows for the same (order_id, variant_id) are allowed,
    # alongside at most one 'active' row.
    db_session.add_all(
        [
            InventoryReservation(
                order_id=order.id,
                variant_id=variant.id,
                quantity=1,
                status="expired",
                expires_at=expires_at,
                resolved_at=datetime.now(UTC),
            ),
            InventoryReservation(
                order_id=order.id,
                variant_id=variant.id,
                quantity=2,
                status="released",
                expires_at=expires_at,
                resolved_at=datetime.now(UTC),
            ),
            InventoryReservation(
                order_id=order.id,
                variant_id=variant.id,
                quantity=3,
                status="active",
                expires_at=expires_at,
            ),
        ]
    )
    db_session.commit()

    # Second 'active' reservation for same (order_id, variant_id) rejected by partial unique index.
    db_session.add(
        InventoryReservation(
            order_id=order.id,
            variant_id=variant.id,
            quantity=1,
            status="active",
            expires_at=expires_at,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Invalid quantity / status rejected.
    v2 = _create_variant(session=db_session)
    for bad_res in ({"quantity": 0}, {"quantity": -2}, {"status": "cancelled"}):
        params = {
            "order_id": order.id,
            "variant_id": v2.id,
            "quantity": 1,
            "status": "active",
            "expires_at": expires_at,
        }
        params.update(bad_res)
        db_session.add(InventoryReservation(**params))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    # ON DELETE RESTRICT from orders and product_variants.
    db_session.delete(order)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    db_session.delete(variant)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


# ---------------------------------------------------------------------------
# 5. Payment Attempts & Payment Events Constraints and Partial Unique Indexes
# ---------------------------------------------------------------------------


def test_payment_attempts_and_events_constraints_and_partial_unique(
    db_session: Session,
) -> None:
    user = _create_user(session=db_session)
    order = _create_order(db_session, user_id=user.id)

    # Multiple attempts with NULL provider or NULL provider_order_id are allowed.
    attempt_null_1 = PaymentAttempt(
        order_id=order.id,
        provider=None,
        provider_order_id=None,
        payment_method="cod",
        amount_minor=18000,
        status="cod_pending",
    )
    attempt_null_2 = PaymentAttempt(
        order_id=order.id,
        provider="stubpay",
        provider_order_id=None,
        payment_method="upi",
        amount_minor=18000,
        status="pending",
    )
    attempt_provider = PaymentAttempt(
        order_id=order.id,
        provider="stubpay",
        provider_order_id="prov-order-123",
        payment_method="upi",
        amount_minor=18000,
        status="pending",
    )
    db_session.add_all([attempt_null_1, attempt_null_2, attempt_provider])
    db_session.commit()

    # Duplicate non-null (provider, provider_order_id) rejected by partial unique index.
    db_session.add(
        PaymentAttempt(
            order_id=order.id,
            provider="stubpay",
            provider_order_id="prov-order-123",
            payment_method="upi",
            amount_minor=18000,
            status="pending",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Check constraints on PaymentAttempt.
    for bad_attempt in (
        {"provider": "   "},
        {"provider_order_id": "   "},
        {"payment_method": ""},
        {"amount_minor": -1},
        {"currency": "inr"},
        {"status": "unknown"},
    ):
        params = {
            "order_id": order.id,
            "payment_method": "upi",
            "amount_minor": 1000,
            "status": "pending",
        }
        params.update(bad_attempt)
        db_session.add(PaymentAttempt(**params))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    # PaymentEvent unique (provider, provider_event_id), check constraints & ON DELETE SET NULL.
    evt = PaymentEvent(
        payment_attempt_id=attempt_provider.id,
        provider="stubpay",
        provider_event_id="evt-001",
        event_type="payment.captured",
        payload={"ok": True},
    )
    db_session.add(evt)
    db_session.commit()

    db_session.add(
        PaymentEvent(
            payment_attempt_id=attempt_provider.id,
            provider="stubpay",
            provider_event_id="evt-001",
            event_type="payment.captured",
            payload={"dup": True},
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    for bad_evt in (
        {"provider": "  "},
        {"provider_event_id": ""},
        {"event_type": "   "},
    ):
        params = {
            "provider": "stubpay",
            "provider_event_id": f"evt-{uuid.uuid4().hex[:6]}",
            "event_type": "payment.captured",
            "payload": {},
        }
        params.update(bad_evt)
        db_session.add(PaymentEvent(**params))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    # ON DELETE SET NULL from payment_attempts -> payment_events.
    db_session.delete(attempt_provider)
    db_session.commit()
    db_session.expire(evt)
    assert evt.payment_attempt_id is None

    # ON DELETE RESTRICT from orders -> payment_attempts.
    db_session.delete(order)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


# ---------------------------------------------------------------------------
# 6. Idempotency Records Constraints & ON DELETE CASCADE
# ---------------------------------------------------------------------------


def test_idempotency_records_constraints_and_cascade(db_session: Session) -> None:
    user_a = _create_user(session=db_session)
    user_b = _create_user(session=db_session)
    expires_at = datetime.now(UTC) + timedelta(hours=24)

    rec_a = IdempotencyRecord(
        user_id=user_a.id,
        scope="orders:create",
        idempotency_key="key-1",
        request_hash="hash-1",
        response_status=201,
        response_body={"id": "ord-1"},
        expires_at=expires_at,
    )
    # Same scope + key for a different user is allowed.
    rec_b = IdempotencyRecord(
        user_id=user_b.id,
        scope="orders:create",
        idempotency_key="key-1",
        request_hash="hash-1",
        response_status=201,
        response_body={"id": "ord-2"},
        expires_at=expires_at,
    )
    db_session.add_all([rec_a, rec_b])
    db_session.commit()

    # Duplicate (user_id, scope, idempotency_key) rejected.
    db_session.add(
        IdempotencyRecord(
            user_id=user_a.id,
            scope="orders:create",
            idempotency_key="key-1",
            request_hash="hash-2",
            response_status=201,
            response_body={"id": "ord-dup"},
            expires_at=expires_at,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    for bad_rec in (
        {"scope": "   "},
        {"idempotency_key": ""},
        {"request_hash": "  "},
        {"response_status": 99},
        {"response_status": 600},
    ):
        params = {
            "user_id": user_a.id,
            "scope": "orders:create",
            "idempotency_key": f"key-{uuid.uuid4().hex[:6]}",
            "request_hash": "hash-valid",
            "response_status": 200,
            "response_body": {},
            "expires_at": expires_at,
        }
        params.update(bad_rec)
        db_session.add(IdempotencyRecord(**params))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    # ON DELETE CASCADE from users -> idempotency_records.
    user_a_id = user_a.id
    db_session.delete(user_a)
    db_session.commit()
    db_session.expire_all()
    assert (
        db_session.scalars(
            select(IdempotencyRecord.id).where(IdempotencyRecord.user_id == user_a_id)
        ).all()
        == []
    )
