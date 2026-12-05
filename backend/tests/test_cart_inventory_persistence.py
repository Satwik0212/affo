"""PostgreSQL persistence, constraint, and ORM metadata tests for S4 cart & inventory schema."""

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
    Cart,
    CartItem,
    Category,
    InventoryBalance,
    InventoryMovement,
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


def _create_user(
    session: Session,
    *,
    name: str = "Asha Devi",
    phone: str | None = None,
    role: str = "customer",
) -> User:
    user = User(
        name=name,
        phone=phone if phone is not None else f"+9198{uuid.uuid4().int % 100_000_000:08d}",
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaA",
        role=role,
    )
    session.add(user)
    session.commit()
    return user


def _create_category(session: Session, *, name: str = "Produce") -> Category:
    category = Category(name=name, slug=f"cat-{uuid.uuid4().hex[:8]}")
    session.add(category)
    session.commit()
    return category


def _create_product(
    session: Session, *, category_id: uuid.UUID, name: str = "Organic Tomatoes"
) -> Product:
    product = Product(
        category_id=category_id,
        name=name,
        slug=f"prod-{uuid.uuid4().hex[:8]}",
        status="active",
    )
    session.add(product)
    session.commit()
    return product


def _create_variant(
    session: Session,
    *,
    product_id: uuid.UUID,
    unit: str | None = None,
    price_minor: int = 12000,
) -> ProductVariant:
    variant = ProductVariant(
        product_id=product_id,
        sku=f"SKU-{uuid.uuid4().hex[:8].upper()}",
        label="500 g Pack",
        unit=unit or f"u-{uuid.uuid4().hex[:6]}",
        price_minor=price_minor,
    )
    session.add(variant)
    session.commit()
    return variant


# ---------------------------------------------------------------------------
# 1. ORM Metadata & Naming Verification (Unit)
# ---------------------------------------------------------------------------


def test_s4_orm_metadata_scope_and_naming_conventions() -> None:
    s4_tables = {"carts", "cart_items", "inventory_balances", "inventory_movements"}
    assert s4_tables.issubset(Base.metadata.tables.keys())

    for deferred_table in (
        "inventory",
        "inventory_reservations",
        "checkout_quotes",
        "checkout_quote_items",
        "delivery_zones",
        "delivery_slots",
        "orders",
        "payments",
        "wallet",
        "referrals",
        "audit_events",
        "otp_challenges",
    ):
        assert deferred_table not in Base.metadata.tables

    assert "updated_at" not in InventoryMovement.__table__.columns
    assert "created_at" not in InventoryBalance.__table__.columns
    assert "guest_token" not in Cart.__table__.columns

    expected_pks = {
        "carts": "pk_carts",
        "cart_items": "pk_cart_items",
        "inventory_balances": "pk_inventory_balances",
        "inventory_movements": "pk_inventory_movements",
    }
    expected_fks = {
        "carts": {"fk_carts_user_id_users"},
        "cart_items": {
            "fk_cart_items_cart_id_carts",
            "fk_cart_items_variant_id_product_variants",
        },
        "inventory_balances": {"fk_inventory_balances_variant_id_product_variants"},
        "inventory_movements": {
            "fk_inventory_movements_variant_id_product_variants",
            "fk_inventory_movements_actor_user_id_users",
        },
    }
    expected_fk_ondelete = {
        "carts": {"fk_carts_user_id_users": "CASCADE"},
        "cart_items": {
            "fk_cart_items_cart_id_carts": "CASCADE",
            "fk_cart_items_variant_id_product_variants": "RESTRICT",
        },
        "inventory_balances": {
            "fk_inventory_balances_variant_id_product_variants": "RESTRICT",
        },
        "inventory_movements": {
            "fk_inventory_movements_variant_id_product_variants": "RESTRICT",
            "fk_inventory_movements_actor_user_id_users": "RESTRICT",
        },
    }
    expected_uqs = {
        "carts": {"uq_carts_user_id"},
        "cart_items": {"uq_cart_items_cart_id_variant_id"},
        "inventory_balances": set(),
        "inventory_movements": set(),
    }
    expected_cks = {
        "carts": set(),
        "cart_items": {"ck_cart_items_quantity_positive"},
        "inventory_balances": {
            "ck_inventory_balances_on_hand_non_negative",
            "ck_inventory_balances_reserved_non_negative",
            "ck_inventory_balances_reserved_lte_on_hand",
        },
        "inventory_movements": {
            "ck_inventory_movements_movement_type_valid",
            "ck_inventory_movements_resulting_on_hand_non_negative",
            "ck_inventory_movements_resulting_reserved_non_negative",
            "ck_inventory_movements_resulting_reserved_lte_on_hand",
            "ck_inventory_movements_reason_non_empty",
            "ck_inventory_movements_reference_type_non_empty",
        },
    }
    expected_indexes = {
        "carts": set(),
        "cart_items": {"ix_cart_items_variant_id"},
        "inventory_balances": set(),
        "inventory_movements": {
            "ix_inventory_movements_variant_id_created_at_id",
            "ix_inventory_movements_reference_type_reference_id",
        },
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
        assert fks == expected_fks[table_name]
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


# ---------------------------------------------------------------------------
# 2. Carts & Cart Items
# ---------------------------------------------------------------------------


def test_cart_defaults_and_single_cart_per_user(db_session: Session) -> None:
    user_a = _create_user(db_session)
    user_b = _create_user(db_session)

    cart_a = Cart(user_id=user_a.id)
    db_session.add(cart_a)
    db_session.commit()

    assert cart_a.id is not None
    assert cart_a.created_at is not None
    assert cart_a.updated_at is not None

    cart_b = Cart(user_id=user_b.id)
    db_session.add(cart_b)
    db_session.commit()

    db_session.add(Cart(user_id=user_a.id))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_cart_item_creation_ordering_uniqueness_and_quantity_check(
    db_session: Session,
) -> None:
    user_a = _create_user(db_session)
    user_b = _create_user(db_session)
    cart_a = Cart(user_id=user_a.id)
    cart_b = Cart(user_id=user_b.id)
    db_session.add_all([cart_a, cart_b])
    db_session.commit()

    cat = _create_category(db_session)
    prod = _create_product(db_session, category_id=cat.id)
    v1 = _create_variant(db_session, product_id=prod.id, unit="250g")
    v2 = _create_variant(db_session, product_id=prod.id, unit="500g")
    v3 = _create_variant(db_session, product_id=prod.id, unit="1kg")

    t0 = datetime(2026, 12, 5, 10, 0, 0, tzinfo=UTC)
    t1 = t0 + timedelta(seconds=5)
    low_id, high_id = sorted([uuid.uuid4(), uuid.uuid4()])

    item_late = CartItem(cart_id=cart_a.id, variant_id=v3.id, quantity=1, created_at=t1)
    item_tie_high = CartItem(
        id=high_id, cart_id=cart_a.id, variant_id=v2.id, quantity=100, created_at=t0
    )
    item_tie_low = CartItem(
        id=low_id, cart_id=cart_a.id, variant_id=v1.id, quantity=2, created_at=t0
    )
    db_session.add_all([item_late, item_tie_high, item_tie_low])
    db_session.commit()

    assert item_tie_low.id == low_id
    assert item_tie_low.created_at is not None
    assert item_tie_low.updated_at is not None
    assert item_tie_high.quantity == 100

    db_session.expire(cart_a, ["items"])
    assert [item.id for item in cart_a.items] == [
        item_tie_low.id,
        item_tie_high.id,
        item_late.id,
    ]

    # Duplicate (cart_id, variant_id) in same cart rejected.
    db_session.add(CartItem(cart_id=cart_a.id, variant_id=v1.id, quantity=1))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Same variant_id in another user's cart is permitted.
    other_cart_item = CartItem(cart_id=cart_b.id, variant_id=v1.id, quantity=3)
    db_session.add(other_cart_item)
    db_session.commit()
    assert other_cart_item.id is not None

    # Quantity <= 0 rejected by ck_cart_items_quantity_positive.
    v4 = _create_variant(db_session, product_id=prod.id, unit="2kg")
    for bad_qty in (0, -1):
        db_session.add(CartItem(cart_id=cart_a.id, variant_id=v4.id, quantity=bad_qty))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_cart_and_cart_item_on_delete_cascade_and_restrict(db_session: Session) -> None:
    user_a = _create_user(db_session)
    user_b = _create_user(db_session)
    cat = _create_category(db_session)
    prod = _create_product(db_session, category_id=cat.id)
    v1 = _create_variant(db_session, product_id=prod.id, unit="250g")
    v2 = _create_variant(db_session, product_id=prod.id, unit="500g")

    cart_a = Cart(user_id=user_a.id)
    cart_b = Cart(user_id=user_b.id)
    db_session.add_all([cart_a, cart_b])
    db_session.commit()
    cart_a_id = cart_a.id
    cart_b_id = cart_b.id
    user_b_id = user_b.id
    v1_id = v1.id
    v2_id = v2.id

    item_a = CartItem(cart_id=cart_a_id, variant_id=v1_id, quantity=2)
    item_b = CartItem(cart_id=cart_b_id, variant_id=v2_id, quantity=1)
    db_session.add_all([item_a, item_b])
    db_session.commit()

    # Deleting Cart cascades to its CartItem rows.
    db_session.delete(cart_a)
    db_session.commit()
    db_session.expire_all()
    assert db_session.scalars(select(CartItem.id).where(CartItem.cart_id == cart_a_id)).all() == []
    assert db_session.get(ProductVariant, v1_id) is not None

    # Deleting User cascades to Cart and its CartItem rows.
    db_session.delete(user_b)
    db_session.commit()
    db_session.expire_all()
    assert db_session.scalars(select(Cart.id).where(Cart.user_id == user_b_id)).all() == []
    assert db_session.scalars(select(CartItem.id).where(CartItem.cart_id == cart_b_id)).all() == []

    # Deleting ProductVariant referenced by CartItem fails with ON DELETE RESTRICT.
    user_c = _create_user(db_session)
    cart_c = Cart(user_id=user_c.id)
    db_session.add(cart_c)
    db_session.commit()
    item_c = CartItem(cart_id=cart_c.id, variant_id=v2_id, quantity=4)
    db_session.add(item_c)
    db_session.commit()

    # Ensure loaded relationships do not alter RESTRICT behavior.
    _ = item_c.variant, cart_c.items
    v2_loaded = db_session.get(ProductVariant, v2_id)
    assert v2_loaded is not None
    db_session.delete(v2_loaded)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
    assert db_session.get(ProductVariant, v2_id) is not None


# ---------------------------------------------------------------------------
# 3. Inventory Balances
# ---------------------------------------------------------------------------


def test_inventory_balance_defaults_and_bounds(db_session: Session) -> None:
    cat = _create_category(db_session)
    prod = _create_product(db_session, category_id=cat.id)
    v_default = _create_variant(db_session, product_id=prod.id, unit="100g")
    v_headroom = _create_variant(db_session, product_id=prod.id, unit="250g")
    v_full = _create_variant(db_session, product_id=prod.id, unit="500g")

    bal_default = InventoryBalance(variant_id=v_default.id)
    bal_headroom = InventoryBalance(variant_id=v_headroom.id, on_hand=10, reserved=0)
    bal_full = InventoryBalance(variant_id=v_full.id, on_hand=10, reserved=10)
    db_session.add_all([bal_default, bal_headroom, bal_full])
    db_session.commit()

    assert bal_default.on_hand == 0
    assert bal_default.reserved == 0
    assert bal_default.updated_at is not None

    v_bad = _create_variant(db_session, product_id=prod.id, unit="1kg")
    for on_hand, reserved in ((-1, 0), (10, -1), (5, 6)):
        db_session.add(InventoryBalance(variant_id=v_bad.id, on_hand=on_hand, reserved=reserved))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_inventory_balance_on_delete_restrict(db_session: Session) -> None:
    cat = _create_category(db_session)
    prod = _create_product(db_session, category_id=cat.id)
    variant = _create_variant(db_session, product_id=prod.id, unit="500g")

    balance = InventoryBalance(variant_id=variant.id, on_hand=8, reserved=2)
    db_session.add(balance)
    db_session.commit()
    _ = balance.variant

    db_session.delete(variant)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
    assert db_session.get(ProductVariant, variant.id) is not None


# ---------------------------------------------------------------------------
# 4. Inventory Movements (Append-Only Ledger)
# ---------------------------------------------------------------------------


def test_inventory_movement_append_only_defaults_and_types(db_session: Session) -> None:
    assert "updated_at" not in InventoryMovement.__table__.columns
    assert not hasattr(InventoryMovement, "updated_at")

    cat = _create_category(db_session)
    prod = _create_product(db_session, category_id=cat.id)
    variant = _create_variant(db_session, product_id=prod.id, unit="500g")
    admin_user = _create_user(db_session, role="admin")

    system_movement = InventoryMovement(
        variant_id=variant.id,
        movement_type="restock",
        delta_on_hand=10,
        resulting_on_hand=10,
        resulting_reserved=0,
        reason="Initial harvest intake",
    )
    db_session.add(system_movement)
    db_session.commit()

    assert system_movement.id is not None
    assert system_movement.delta_reserved == 0
    assert system_movement.actor_user_id is None
    assert system_movement.reference_type is None
    assert system_movement.reference_id is None
    assert system_movement.created_at is not None

    ref_id = uuid.uuid4()
    for movement_type in (
        "admin_adjustment",
        "reserve",
        "release",
        "capture",
        "restock",
        "expire",
    ):
        row = InventoryMovement(
            variant_id=variant.id,
            movement_type=movement_type,
            delta_on_hand=1,
            delta_reserved=0,
            resulting_on_hand=11,
            resulting_reserved=0,
            reason=f"Check {movement_type}",
            actor_user_id=admin_user.id,
            reference_type="admin_console",
            reference_id=ref_id,
        )
        db_session.add(row)
        db_session.commit()
        assert row.actor_user_id == admin_user.id
        assert row.reference_id == ref_id

    for bad_type in ("", "unknown", "RESERVE"):
        db_session.add(
            InventoryMovement(
                variant_id=variant.id,
                movement_type=bad_type,
                delta_on_hand=1,
                delta_reserved=0,
                resulting_on_hand=11,
                resulting_reserved=0,
                reason="Invalid type check",
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_inventory_movement_resulting_bounds_and_non_empty_checks(
    db_session: Session,
) -> None:
    cat = _create_category(db_session)
    prod = _create_product(db_session, category_id=cat.id)
    variant = _create_variant(db_session, product_id=prod.id, unit="500g")

    for res_on_hand, res_reserved in ((-1, 0), (5, -1), (5, 6)):
        db_session.add(
            InventoryMovement(
                variant_id=variant.id,
                movement_type="admin_adjustment",
                delta_on_hand=0,
                delta_reserved=0,
                resulting_on_hand=res_on_hand,
                resulting_reserved=res_reserved,
                reason="Invalid resulting balance",
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    for bad_text in ("", "   ", "\t", "\n"):
        db_session.add(
            InventoryMovement(
                variant_id=variant.id,
                movement_type="restock",
                delta_on_hand=5,
                delta_reserved=0,
                resulting_on_hand=5,
                resulting_reserved=0,
                reason=bad_text,
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

        db_session.add(
            InventoryMovement(
                variant_id=variant.id,
                movement_type="restock",
                delta_on_hand=5,
                delta_reserved=0,
                resulting_on_hand=5,
                resulting_reserved=0,
                reason="Valid reason",
                reference_type=bad_text,
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_inventory_movement_on_delete_restrict_for_variant_and_actor(
    db_session: Session,
) -> None:
    cat = _create_category(db_session)
    prod = _create_product(db_session, category_id=cat.id)
    variant = _create_variant(db_session, product_id=prod.id, unit="500g")
    actor = _create_user(db_session, role="admin")

    movement = InventoryMovement(
        variant_id=variant.id,
        movement_type="admin_adjustment",
        delta_on_hand=5,
        delta_reserved=0,
        resulting_on_hand=5,
        resulting_reserved=0,
        reason="Audit stock count",
        actor_user_id=actor.id,
    )
    db_session.add(movement)
    db_session.commit()
    _ = movement.variant, movement.actor_user

    db_session.delete(variant)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
    assert db_session.get(ProductVariant, variant.id) is not None

    db_session.delete(actor)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
    assert db_session.get(User, actor.id) is not None
