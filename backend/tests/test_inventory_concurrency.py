"""PostgreSQL concurrency tests for S4 cart & inventory locking and race safety."""

import threading
import uuid
from collections import Counter
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor

import pytest
from alembic import command
from sqlalchemy import Engine, create_engine, delete, func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ConflictError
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
from app.services import inventory as inventory_service
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def pg_concurrency_engine() -> Generator[Engine, None, None]:
    """Ensure Alembic head and provide a multi-threaded engine for concurrency tests."""
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping PostgreSQL concurrency tests."
        )

    assert_distinct_test_database_target(test_db_url, settings.database_url)

    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url, pool_size=10, max_overflow=10)
    try:
        yield engine
    finally:
        engine.dispose()


class _CommittedScope:
    """Tracks committed fixture rows and cleans them up in reverse FK order."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.category_ids: list[uuid.UUID] = []
        self.product_ids: list[uuid.UUID] = []
        self.variant_ids: list[uuid.UUID] = []
        self.user_ids: list[uuid.UUID] = []

    def create_user(self, *, role: str = "customer") -> uuid.UUID:
        user_id = uuid.uuid4()
        self.user_ids.append(user_id)
        user = User(
            id=user_id,
            name="Concurrency User",
            phone=f"+9197{user_id.int % 100_000_000:08d}",
            password_hash="$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaA",
            role=role,
        )
        with Session(self.engine) as session:
            session.add(user)
            session.commit()
        return user_id

    def create_variant_with_balance(
        self,
        *,
        on_hand: int,
        reserved: int,
        product_id: uuid.UUID | None = None,
    ) -> uuid.UUID:
        with Session(self.engine) as session:
            if product_id is None:
                cat_id = uuid.uuid4()
                self.category_ids.append(cat_id)
                category = Category(
                    id=cat_id,
                    name="Concurrency Produce",
                    slug=f"conc-cat-{cat_id.hex[:8]}",
                )
                session.add(category)

                prod_id = uuid.uuid4()
                self.product_ids.append(prod_id)
                product = Product(
                    id=prod_id,
                    category_id=cat_id,
                    name="Concurrency Product",
                    slug=f"conc-prod-{prod_id.hex[:8]}",
                    status="active",
                )
                session.add(product)
                product_id = prod_id

            variant_id = uuid.uuid4()
            self.variant_ids.append(variant_id)
            variant = ProductVariant(
                id=variant_id,
                product_id=product_id,
                sku=f"CONC-{variant_id.hex[:8].upper()}",
                label="500 g Pack",
                unit=f"u-{variant_id.hex[:6]}",
                price_minor=15000,
            )
            session.add(variant)
            session.flush()

            balance = InventoryBalance(
                variant_id=variant_id,
                on_hand=on_hand,
                reserved=reserved,
            )
            session.add(balance)
            session.commit()
            return variant_id

    def cleanup(self) -> None:
        with Session(self.engine) as session:
            if self.variant_ids:
                session.execute(
                    delete(InventoryMovement).where(
                        InventoryMovement.variant_id.in_(self.variant_ids)
                    )
                )
                session.execute(
                    delete(InventoryBalance).where(
                        InventoryBalance.variant_id.in_(self.variant_ids)
                    )
                )
                session.execute(
                    delete(CartItem).where(CartItem.variant_id.in_(self.variant_ids))
                )
            if self.user_ids:
                session.execute(
                    delete(InventoryMovement).where(
                        InventoryMovement.actor_user_id.in_(self.user_ids)
                    )
                )
                user_cart_ids = select(Cart.id).where(Cart.user_id.in_(self.user_ids))
                session.execute(
                    delete(CartItem).where(CartItem.cart_id.in_(user_cart_ids))
                )
                session.execute(delete(Cart).where(Cart.user_id.in_(self.user_ids)))
                session.execute(delete(User).where(User.id.in_(self.user_ids)))
            if self.variant_ids:
                session.execute(
                    delete(ProductVariant).where(ProductVariant.id.in_(self.variant_ids))
                )
            if self.product_ids:
                session.execute(delete(Product).where(Product.id.in_(self.product_ids)))
            if self.category_ids:
                session.execute(delete(Category).where(Category.id.in_(self.category_ids)))
            session.commit()


def test_concurrent_stock_reservations_zero_oversell(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        variant_id = scope.create_variant_with_balance(on_hand=5, reserved=0)
        worker_count = 10
        barrier = threading.Barrier(worker_count)

        def reserve_one() -> str:
            with Session(pg_concurrency_engine) as session:
                barrier.wait(timeout=15)
                balance = session.scalar(
                    select(InventoryBalance)
                    .where(InventoryBalance.variant_id == variant_id)
                    .with_for_update()
                )
                assert balance is not None
                if balance.on_hand - balance.reserved >= 1:
                    balance.reserved += 1
                    session.add(
                        InventoryMovement(
                            variant_id=variant_id,
                            movement_type="reserve",
                            delta_on_hand=0,
                            delta_reserved=1,
                            resulting_on_hand=balance.on_hand,
                            resulting_reserved=balance.reserved,
                            reason="Concurrent reservation",
                            reference_type="cart",
                            reference_id=uuid.uuid4(),
                        )
                    )
                    session.commit()
                    return "reserved"
                session.rollback()
                return "insufficient_stock"

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            futures = [executor.submit(reserve_one) for _ in range(worker_count)]
            outcomes = [future.result() for future in futures]

        assert outcomes.count("reserved") == 5
        assert outcomes.count("insufficient_stock") == 5

        with Session(pg_concurrency_engine) as session:
            final_balance = session.get(InventoryBalance, variant_id)
            assert final_balance is not None
            assert final_balance.on_hand == 5
            assert final_balance.reserved == 5
            assert final_balance.reserved <= final_balance.on_hand

            movements = session.scalars(
                select(InventoryMovement).where(
                    InventoryMovement.variant_id == variant_id,
                    InventoryMovement.movement_type == "reserve",
                )
            ).all()
            assert len(movements) == 5
            assert sum(m.delta_reserved for m in movements) == 5
    finally:
        scope.cleanup()


def test_concurrent_stock_updates_and_admin_adjustments(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        variant_id = scope.create_variant_with_balance(on_hand=10, reserved=4)
        admin_user_id = scope.create_user(role="admin")

        # Initial on_hand=10, reserved=4; max_total_restock_delta=4 -> max headroom is 10.
        # Combined valid negative adjustments (-2 + -1 = -3) keep on_hand >= 7 >= reserved (4)
        # under all schedules; -20 strictly exceeds headroom (14 - 20 = -6 < 4) under all schedules.
        operations = [
            ("restock", 2),
            ("restock", 2),
            ("admin_adjustment", -2),
            ("admin_adjustment", -1),
            ("admin_adjustment", -20),
        ]
        barrier = threading.Barrier(len(operations))

        def apply_stock_change(movement_type: str, delta: int) -> tuple[str, int]:
            with Session(pg_concurrency_engine) as session:
                barrier.wait(timeout=15)
                balance = session.scalar(
                    select(InventoryBalance)
                    .where(InventoryBalance.variant_id == variant_id)
                    .with_for_update()
                )
                assert balance is not None
                new_on_hand = balance.on_hand + delta
                if new_on_hand >= balance.reserved and new_on_hand >= 0:
                    balance.on_hand = new_on_hand
                    session.add(
                        InventoryMovement(
                            variant_id=variant_id,
                            movement_type=movement_type,
                            delta_on_hand=delta,
                            delta_reserved=0,
                            resulting_on_hand=new_on_hand,
                            resulting_reserved=balance.reserved,
                            reason=f"Concurrent {movement_type} ({delta})",
                            actor_user_id=admin_user_id,
                        )
                    )
                    session.commit()
                    return ("committed", delta)
                session.rollback()
                return ("rejected", delta)

        with ThreadPoolExecutor(max_workers=len(operations)) as executor:
            futures = [
                executor.submit(apply_stock_change, mtype, delta)
                for mtype, delta in operations
            ]
            outcomes = [future.result() for future in futures]

        counts = Counter(outcomes)
        assert counts[("committed", 2)] == 2
        assert counts[("committed", -2)] == 1
        assert counts[("committed", -1)] == 1
        assert counts[("rejected", -20)] == 1

        with Session(pg_concurrency_engine) as session:
            final_balance = session.get(InventoryBalance, variant_id)
            assert final_balance is not None
            assert final_balance.on_hand == 11
            assert final_balance.reserved == 4
            assert final_balance.on_hand >= final_balance.reserved >= 0

            movements = session.scalars(
                select(InventoryMovement).where(InventoryMovement.variant_id == variant_id)
            ).all()
            assert len(movements) == 4
            assert 10 + sum(m.delta_on_hand for m in movements) == final_balance.on_hand
    finally:
        scope.cleanup()


def test_deterministic_ascending_variant_id_locking_zero_deadlocks(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        v_a_id = scope.create_variant_with_balance(on_hand=50, reserved=0)
        v_b_id = scope.create_variant_with_balance(on_hand=50, reserved=0)

        worker_count = 10
        rounds = 3
        round_barriers = [threading.Barrier(worker_count) for _ in range(rounds)]

        def lock_and_reserve_pair(requested_ids: list[uuid.UUID]) -> int:
            ordered_ids = sorted(requested_ids)
            committed = 0
            for round_idx in range(rounds):
                with Session(pg_concurrency_engine) as session:
                    round_barriers[round_idx].wait(timeout=15)
                    balances = session.scalars(
                        select(InventoryBalance)
                        .where(InventoryBalance.variant_id.in_(ordered_ids))
                        .order_by(InventoryBalance.variant_id.asc())
                        .with_for_update()
                    ).all()
                    assert [b.variant_id for b in balances] == ordered_ids
                    for balance in balances:
                        assert balance.on_hand - balance.reserved >= 1
                        balance.reserved += 1
                        session.add(
                            InventoryMovement(
                                variant_id=balance.variant_id,
                                movement_type="reserve",
                                delta_on_hand=0,
                                delta_reserved=1,
                                resulting_on_hand=balance.on_hand,
                                resulting_reserved=balance.reserved,
                                reason="Deterministic multi-variant reserve",
                            )
                        )
                    session.commit()
                    committed += 1
            return committed

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            futures = [
                executor.submit(
                    lock_and_reserve_pair,
                    [v_a_id, v_b_id] if idx % 2 == 0 else [v_b_id, v_a_id],
                )
                for idx in range(worker_count)
            ]
            results = [future.result() for future in futures]

        assert results == [rounds] * worker_count
        expected_reserved = worker_count * rounds

        with Session(pg_concurrency_engine) as session:
            for variant_id in (v_a_id, v_b_id):
                bal = session.get(InventoryBalance, variant_id)
                assert bal is not None
                assert bal.on_hand == 50
                assert bal.reserved == expected_reserved

                movements = session.scalars(
                    select(InventoryMovement).where(InventoryMovement.variant_id == variant_id)
                ).all()
                assert len(movements) == expected_reserved
                assert sum(m.delta_reserved for m in movements) == expected_reserved
    finally:
        scope.cleanup()


def test_concurrent_cart_creation_on_conflict_read_committed(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        user_id = scope.create_user()
        worker_count = 8
        barrier = threading.Barrier(worker_count)

        def get_or_create_cart() -> uuid.UUID:
            with pg_concurrency_engine.connect().execution_options(
                isolation_level="READ COMMITTED"
            ) as conn:
                with Session(bind=conn) as session:
                    isolation = session.execute(text("SHOW transaction_isolation")).scalar_one()
                    assert isolation == "read committed"
                    session.rollback()

                    barrier.wait(timeout=15)
                    stmt = (
                        pg_insert(Cart)
                        .values(id=uuid.uuid4(), user_id=user_id)
                        .on_conflict_do_nothing(index_elements=[Cart.user_id])
                    )
                    session.execute(stmt)
                    cart_id = session.scalar(select(Cart.id).where(Cart.user_id == user_id))
                    session.commit()
                    assert cart_id is not None
                    return cart_id

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            futures = [executor.submit(get_or_create_cart) for _ in range(worker_count)]
            cart_ids = [future.result() for future in futures]

        assert len(cart_ids) == worker_count
        assert len(set(cart_ids)) == 1

        with Session(pg_concurrency_engine) as session:
            cart_count = session.scalar(
                select(func.count()).select_from(Cart).where(Cart.user_id == user_id)
            )
            assert cart_count == 1
    finally:
        scope.cleanup()


def test_concurrent_admin_inventory_adjustments_serialize_with_for_update(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        admin_id = scope.create_user(role="admin")
        variant_id = scope.create_variant_with_balance(on_hand=10, reserved=2)
        worker_count = 6
        barrier = threading.Barrier(worker_count)

        def worker(idx: int) -> str:
            with pg_concurrency_engine.connect().execution_options(
                isolation_level="READ COMMITTED"
            ) as conn:
                with Session(bind=conn) as session:
                    barrier.wait(timeout=15)
                    try:
                        inventory_service.adjust_inventory(
                            session,
                            variant_id=variant_id,
                            delta=-3,
                            reason=f"Concurrent deduction {idx}",
                            actor_user_id=admin_id,
                        )
                        session.commit()
                        return "ok"
                    except ConflictError:
                        session.rollback()
                        return "conflict"

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            outcomes = list(executor.map(worker, range(worker_count)))

        counts = Counter(outcomes)
        # Available is 10 - 2 = 8, so at most 2 deductions of -3 can succeed (10 -> 7 -> 4 >= 2).
        assert counts["ok"] == 2
        assert counts["conflict"] == 4

        with Session(pg_concurrency_engine) as session:
            balance = session.scalar(
                select(InventoryBalance).where(InventoryBalance.variant_id == variant_id)
            )
            assert balance is not None
            assert balance.on_hand == 4
            assert balance.reserved == 2

            movements = session.scalars(
                select(InventoryMovement).where(InventoryMovement.variant_id == variant_id)
            ).all()
            assert len(movements) == 2
    finally:
        scope.cleanup()
