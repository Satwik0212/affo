"""PostgreSQL concurrency, idempotency, reservation lifecycle, and webhook dedup tests."""

import threading
import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from sqlalchemy import Engine, create_engine, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import (
    IdempotencyConflictError,
    InsufficientStockError,
    InvalidStateTransitionError,
    ReservationExpiredError,
    ValidationDomainError,
)
from app.models import (
    Address,
    Cart,
    CartItem,
    Category,
    CheckoutQuote,
    CheckoutQuoteItem,
    IdempotencyRecord,
    InventoryBalance,
    InventoryMovement,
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
from app.services.checkout import (
    create_checkout_quote,
    create_order_from_cart,
    execute_idempotent,
)
from app.services.orders import (
    cancel_order,
    capture_order_reservations,
    expire_stale_reservations,
    release_order_reservations,
    transition_order_status,
)
from app.services.payments import capture_cod_payment, process_payment_webhook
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

    engine = create_engine(test_db_url, pool_size=12, max_overflow=12)
    try:
        yield engine
    finally:
        engine.dispose()


class _CommittedScope:
    """Tracks committed S2-S5 test fixtures and deletes them in reverse FK order."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.category_ids: list[uuid.UUID] = []
        self.product_ids: list[uuid.UUID] = []
        self.variant_ids: list[uuid.UUID] = []
        self.user_ids: list[uuid.UUID] = []
        self.address_ids: list[uuid.UUID] = []
        self.event_providers: list[str] = []

    def create_user_with_address(self, *, role: str = "customer") -> tuple[uuid.UUID, uuid.UUID]:
        user_id = uuid.uuid4()
        address_id = uuid.uuid4()
        self.user_ids.append(user_id)
        self.address_ids.append(address_id)
        phone = f"+9194{user_id.int % 100_000_000:08d}"
        with Session(self.engine) as session:
            session.add(
                User(
                    id=user_id,
                    name="S5 Concurrency User",
                    phone=phone,
                    password_hash="$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaA",
                    role=role,
                )
            )
            session.flush()
            from app.models.serviceability import ServiceablePincode

            if (
                session.scalar(
                    select(ServiceablePincode).where(ServiceablePincode.pincode == "560038")
                )
                is None
            ):
                session.add(
                    ServiceablePincode(
                        pincode="560038",
                        city="Bengaluru",
                        state="Karnataka",
                        is_active=True,
                        min_order_minor=0,
                        delivery_fee_minor=0,
                    )
                )
            session.add(
                Address(
                    id=address_id,
                    user_id=user_id,
                    recipient_name="S5 Recipient",
                    phone=phone,
                    line1="77 Orchard Way",
                    locality="Indiranagar",
                    city="Bengaluru",
                    pincode="560038",
                    is_default=True,
                )
            )
            session.commit()
        return user_id, address_id

    def create_variant_with_balance(
        self,
        *,
        on_hand: int | None,
        reserved: int = 0,
        price_minor: int = 15000,
    ) -> uuid.UUID:
        cat_id = uuid.uuid4()
        prod_id = uuid.uuid4()
        variant_id = uuid.uuid4()
        self.category_ids.append(cat_id)
        self.product_ids.append(prod_id)
        self.variant_ids.append(variant_id)
        with Session(self.engine) as session:
            session.add(
                Category(
                    id=cat_id,
                    name="Concurrency Produce",
                    slug=f"s5-cat-{cat_id.hex[:8]}",
                )
            )
            session.flush()
            session.add(
                Product(
                    id=prod_id,
                    category_id=cat_id,
                    name="Concurrency Greens",
                    slug=f"s5-prod-{prod_id.hex[:8]}",
                    status="active",
                )
            )
            session.flush()
            session.add(
                ProductVariant(
                    id=variant_id,
                    product_id=prod_id,
                    sku=f"S5-{variant_id.hex[:8].upper()}",
                    label="500 g Pack",
                    unit=f"u-{variant_id.hex[:6]}",
                    price_minor=price_minor,
                )
            )
            session.flush()
            if on_hand is not None:
                session.add(
                    InventoryBalance(
                        variant_id=variant_id,
                        on_hand=on_hand,
                        reserved=reserved,
                    )
                )
            session.commit()
        return variant_id

    def seed_cart(self, *, user_id: uuid.UUID, items: list[tuple[uuid.UUID, int]]) -> None:
        with Session(self.engine) as session:
            cart = session.scalar(select(Cart).where(Cart.user_id == user_id))
            if cart is None:
                cart = Cart(user_id=user_id)
                session.add(cart)
                session.flush()
            for variant_id, qty in items:
                session.add(CartItem(cart_id=cart.id, variant_id=variant_id, quantity=qty))
            session.commit()

    def cleanup(self) -> None:
        with Session(self.engine) as session:
            order_ids_q = select(Order.id).where(Order.user_id.in_(self.user_ids))
            quote_ids_q = select(CheckoutQuote.id).where(
                CheckoutQuote.user_id.in_(self.user_ids)
            )
            if self.event_providers:
                session.execute(
                    delete(PaymentEvent).where(
                        PaymentEvent.provider.in_(self.event_providers)
                    )
                )
            if self.user_ids:
                attempt_ids_q = select(PaymentAttempt.id).where(
                    PaymentAttempt.order_id.in_(order_ids_q)
                )
                session.execute(
                    delete(PaymentEvent).where(
                        PaymentEvent.payment_attempt_id.in_(attempt_ids_q)
                    )
                )
                session.execute(
                    delete(PaymentAttempt).where(PaymentAttempt.order_id.in_(order_ids_q))
                )
                session.execute(
                    delete(InventoryReservation).where(
                        InventoryReservation.order_id.in_(order_ids_q)
                    )
                )
                session.execute(
                    delete(OrderStatusEvent).where(OrderStatusEvent.order_id.in_(order_ids_q))
                )
                session.execute(delete(OrderItem).where(OrderItem.order_id.in_(order_ids_q)))
                session.execute(delete(Order).where(Order.user_id.in_(self.user_ids)))
                session.execute(
                    delete(CheckoutQuoteItem).where(
                        CheckoutQuoteItem.quote_id.in_(quote_ids_q)
                    )
                )
                session.execute(
                    delete(CheckoutQuote).where(CheckoutQuote.user_id.in_(self.user_ids))
                )
                session.execute(
                    delete(IdempotencyRecord).where(
                        IdempotencyRecord.user_id.in_(self.user_ids)
                    )
                )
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
                cart_ids_q = select(Cart.id).where(Cart.user_id.in_(self.user_ids))
                session.execute(delete(CartItem).where(CartItem.cart_id.in_(cart_ids_q)))
                session.execute(delete(Cart).where(Cart.user_id.in_(self.user_ids)))
                session.execute(delete(Address).where(Address.user_id.in_(self.user_ids)))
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


# ---------------------------------------------------------------------------
# 1. Advisory Quotes & Concurrent Scarce-Stock Checkout
# ---------------------------------------------------------------------------


def test_quote_is_advisory_only_including_missing_cart_and_balance(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        user_id, address_id = scope.create_user_with_address()
        variant_ok = scope.create_variant_with_balance(on_hand=3, reserved=0, price_minor=12000)
        variant_no_bal = scope.create_variant_with_balance(on_hand=None, price_minor=8000)

        with Session(pg_concurrency_engine) as session:
            with pytest.raises(ValidationDomainError, match="Cart is empty"):
                create_checkout_quote(session, user_id=user_id, address_id=address_id)

        scope.seed_cart(user_id=user_id, items=[(variant_ok, 2), (variant_no_bal, 1)])

        with Session(pg_concurrency_engine) as session:
            quote = create_checkout_quote(session, user_id=user_id, address_id=address_id)
            session.commit()
            assert quote.subtotal_minor == 32000
            assert quote.amount_due_minor == 32000
            assert len(quote.issues) == 1
            assert "available 0" in quote.issues[0]

        with Session(pg_concurrency_engine) as session:
            bal = session.get(InventoryBalance, variant_ok)
            assert bal is not None
            assert bal.on_hand == 3
            assert bal.reserved == 0
            assert session.scalars(select(InventoryReservation)).all() == []
            assert (
                session.scalars(
                    select(InventoryMovement).where(
                        InventoryMovement.variant_id == variant_ok
                    )
                ).all()
                == []
            )
    finally:
        scope.cleanup()


def test_concurrent_order_creation_scarce_stock_zero_oversell(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        variant_id = scope.create_variant_with_balance(on_hand=5, reserved=0)
        worker_count = 10
        users = [scope.create_user_with_address() for _ in range(worker_count)]
        for user_id, _ in users:
            scope.seed_cart(user_id=user_id, items=[(variant_id, 1)])

        barrier = threading.Barrier(worker_count)

        def place_order(idx: int) -> str:
            user_id, address_id = users[idx]
            with Session(pg_concurrency_engine) as session:
                barrier.wait(timeout=15)
                try:
                    create_order_from_cart(
                        session,
                        user_id=user_id,
                        address_id=address_id,
                        payment_method="upi",
                        idempotency_key=f"scarce-{idx}",
                    )
                    session.commit()
                    return "created"
                except InsufficientStockError:
                    session.rollback()
                    return "insufficient_stock"

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            outcomes = list(executor.map(place_order, range(worker_count)))

        assert outcomes.count("created") == 5
        assert outcomes.count("insufficient_stock") == 5

        with Session(pg_concurrency_engine) as session:
            bal = session.get(InventoryBalance, variant_id)
            assert bal is not None
            assert bal.on_hand == 5
            assert bal.reserved == 5
            assert bal.reserved <= bal.on_hand

            movements = list(
                session.scalars(
                    select(InventoryMovement).where(
                        InventoryMovement.variant_id == variant_id,
                        InventoryMovement.movement_type == "reserve",
                    )
                )
            )
            assert len(movements) == 5
            assert sum(m.delta_reserved for m in movements) == 5

            reservations = list(
                session.scalars(
                    select(InventoryReservation).where(
                        InventoryReservation.variant_id == variant_id
                    )
                )
            )
            assert len(reservations) == 5
            assert all(r.status == "active" for r in reservations)
    finally:
        scope.cleanup()


def test_concurrent_same_user_distinct_idempotency_keys_serialize_on_cart(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        user_id, address_id = scope.create_user_with_address()
        variant_id = scope.create_variant_with_balance(on_hand=20, reserved=0)
        scope.seed_cart(user_id=user_id, items=[(variant_id, 2)])

        worker_count = 6
        barrier = threading.Barrier(worker_count)

        def submit_with_unique_key(idx: int) -> str:
            with Session(pg_concurrency_engine) as session:
                barrier.wait(timeout=15)
                try:
                    create_order_from_cart(
                        session,
                        user_id=user_id,
                        address_id=address_id,
                        payment_method="upi",
                        idempotency_key=f"distinct-key-{idx}",
                    )
                    session.commit()
                    return "created"
                except ValidationDomainError:
                    session.rollback()
                    return "empty_cart"

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            outcomes = list(executor.map(submit_with_unique_key, range(worker_count)))

        assert outcomes.count("created") == 1
        assert outcomes.count("empty_cart") == worker_count - 1

        with Session(pg_concurrency_engine) as session:
            bal = session.get(InventoryBalance, variant_id)
            assert bal is not None
            assert bal.reserved == 2
            orders = list(session.scalars(select(Order).where(Order.user_id == user_id)))
            assert len(orders) == 1
    finally:
        scope.cleanup()


def test_concurrent_reverse_ordered_cart_items_zero_deadlocks(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        v1 = scope.create_variant_with_balance(on_hand=100, reserved=0)
        v2 = scope.create_variant_with_balance(on_hand=100, reserved=0)
        worker_count = 8
        users = [scope.create_user_with_address() for _ in range(worker_count)]
        for idx, (user_id, _) in enumerate(users):
            pair = [(v1, 1), (v2, 1)] if idx % 2 == 0 else [(v2, 1), (v1, 1)]
            scope.seed_cart(user_id=user_id, items=pair)

        barrier = threading.Barrier(worker_count)

        def create_multi(idx: int) -> uuid.UUID:
            user_id, address_id = users[idx]
            with Session(pg_concurrency_engine) as session:
                barrier.wait(timeout=15)
                result = create_order_from_cart(
                    session,
                    user_id=user_id,
                    address_id=address_id,
                    payment_method="cod",
                    idempotency_key=f"rev-{idx}",
                )
                session.commit()
                return result.order.id

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            order_ids = list(executor.map(create_multi, range(worker_count)))

        assert len(set(order_ids)) == worker_count
        with Session(pg_concurrency_engine) as session:
            for vid in (v1, v2):
                bal = session.get(InventoryBalance, vid)
                assert bal is not None
                assert bal.reserved == worker_count
    finally:
        scope.cleanup()


# ---------------------------------------------------------------------------
# 2. Idempotency Replay, 409 Conflict, Cross-User Isolation & Error Passthrough
# ---------------------------------------------------------------------------


def test_concurrent_and_sequential_idempotency_replay_conflict_and_isolation(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        user_a, addr_a = scope.create_user_with_address()
        user_b, addr_b = scope.create_user_with_address()
        variant_id = scope.create_variant_with_balance(on_hand=20, reserved=0)
        scope.seed_cart(user_id=user_a, items=[(variant_id, 2)])
        scope.seed_cart(user_id=user_b, items=[(variant_id, 1)])

        shared_key = f"idem-shared-{uuid.uuid4().hex[:8]}"
        worker_count = 6
        barrier = threading.Barrier(worker_count)

        def replay_concurrent(idx: int) -> tuple[uuid.UUID, bool]:
            with Session(pg_concurrency_engine) as session:
                barrier.wait(timeout=15)
                res = create_order_from_cart(
                    session,
                    user_id=user_a,
                    address_id=addr_a,
                    payment_method="upi",
                    idempotency_key=shared_key,
                )
                session.commit()
                return res.order.id, res.replayed

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            results = list(executor.map(replay_concurrent, range(worker_count)))

        order_ids = {oid for oid, _ in results}
        replayed_flags = [flag for _, flag in results]
        assert len(order_ids) == 1
        assert replayed_flags.count(False) == 1
        assert replayed_flags.count(True) == worker_count - 1

        # Sequential replay returns same order_id with replayed=True.
        with Session(pg_concurrency_engine) as session:
            seq_replay = create_order_from_cart(
                session,
                user_id=user_a,
                address_id=addr_a,
                payment_method="upi",
                idempotency_key=shared_key,
            )
            assert seq_replay.replayed is True
            assert seq_replay.order.id == next(iter(order_ids))

        # Reusing same key with different payload -> IdempotencyConflictError (409).
        with Session(pg_concurrency_engine) as session:
            with pytest.raises(IdempotencyConflictError) as exc_info:
                create_order_from_cart(
                    session,
                    user_id=user_a,
                    address_id=addr_a,
                    payment_method="cod",
                    idempotency_key=shared_key,
                )
            assert exc_info.value.status_code == 409

        # Same key for user_b is isolated and creates user_b's own order.
        with Session(pg_concurrency_engine) as session:
            user_b_order = create_order_from_cart(
                session,
                user_id=user_b,
                address_id=addr_b,
                payment_method="upi",
                idempotency_key=shared_key,
            )
            session.commit()
            assert user_b_order.replayed is False
            assert user_b_order.order.id != next(iter(order_ids))

        # Unrelated IntegrityError inside handler is NOT masked when no IdempotencyRecord exists.
        with Session(pg_concurrency_engine) as session:
            def broken_handler() -> tuple[int, dict[str, str]]:
                session.add(
                    Order(
                        order_number="   ",
                        user_id=user_a,
                        payment_method="upi",
                        subtotal_minor=100,
                        total_minor=100,
                        amount_due_minor=100,
                        address_snapshot={"city": "Bengaluru"},
                    )
                )
                session.flush()
                return 201, {"ok": "never"}

            with pytest.raises(IntegrityError):
                execute_idempotent(
                    session,
                    user_id=user_a,
                    scope="orders:test",
                    idempotency_key="unrelated-integrity-err",
                    request_hash="abc123",
                    handler=broken_handler,
                )
            session.rollback()

        # Expired IdempotencyRecord re-executes handler cleanly.
        t0 = datetime(2026, 12, 5, 10, 0, 0, tzinfo=UTC)
        calls = 0

        def counting_handler() -> tuple[int, dict[str, int]]:
            nonlocal calls
            calls += 1
            return 200, {"count": calls}

        with Session(pg_concurrency_engine) as session:
            first = execute_idempotent(
                session,
                user_id=user_a,
                scope="orders:test",
                idempotency_key="expiring-key",
                request_hash="hash-exp",
                handler=counting_handler,
                ttl=timedelta(minutes=5),
                now=t0,
            )
            session.commit()
            assert first.replayed is False
            assert first.body == {"count": 1}

        with Session(pg_concurrency_engine) as session:
            second = execute_idempotent(
                session,
                user_id=user_a,
                scope="orders:test",
                idempotency_key="expiring-key",
                request_hash="hash-exp",
                handler=counting_handler,
                ttl=timedelta(minutes=5),
                now=t0 + timedelta(minutes=6),
            )
            session.commit()
            assert second.replayed is False
            assert second.body == {"count": 2}
    finally:
        scope.cleanup()


def test_expired_orders_create_idempotency_key_on_empty_cart_raises_validation_error(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        user_id, addr_id = scope.create_user_with_address()
        variant_id = scope.create_variant_with_balance(on_hand=10, reserved=0)
        scope.seed_cart(user_id=user_id, items=[(variant_id, 1)])

        t0 = datetime(2026, 12, 5, 10, 0, 0, tzinfo=UTC)
        idem_key = f"exp-order-key-{uuid.uuid4().hex[:8]}"
        with Session(pg_concurrency_engine) as session:
            created = create_order_from_cart(
                session,
                user_id=user_id,
                address_id=addr_id,
                payment_method="upi",
                idempotency_key=idem_key,
                now=t0,
            )
            session.commit()
            assert created.replayed is False

        # Cart is now empty. After the 24-hour idempotency TTL expires, reusing the key
        # (with either the same payload or a different payload) must raise ValidationDomainError
        # ("Cart is empty.") rather than replaying the old order or raising 409 conflict.
        expired_now = t0 + timedelta(hours=24, seconds=1)
        with Session(pg_concurrency_engine) as session:
            with pytest.raises(ValidationDomainError, match="Cart is empty"):
                create_order_from_cart(
                    session,
                    user_id=user_id,
                    address_id=addr_id,
                    payment_method="upi",
                    idempotency_key=idem_key,
                    now=expired_now,
                )
            session.rollback()

        with Session(pg_concurrency_engine) as session:
            with pytest.raises(ValidationDomainError, match="Cart is empty"):
                create_order_from_cart(
                    session,
                    user_id=user_id,
                    address_id=addr_id,
                    payment_method="cod",
                    idempotency_key=idem_key,
                    now=expired_now,
                )
            session.rollback()
    finally:
        scope.cleanup()


# ---------------------------------------------------------------------------
# 3. Reservation Lifecycle Idempotency, Paid-Order Restock & Expiry Rules
# ---------------------------------------------------------------------------


def test_reservation_capture_release_idempotency_and_paid_cancel_restock(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    try:
        user_id, addr_id = scope.create_user_with_address()
        variant_id = scope.create_variant_with_balance(on_hand=10, reserved=0)

        # Capture idempotency + guard against releasing captured reservations + paid cancel restock.
        scope.seed_cart(user_id=user_id, items=[(variant_id, 3)])
        with Session(pg_concurrency_engine) as session:
            order = create_order_from_cart(
                session,
                user_id=user_id,
                address_id=addr_id,
                payment_method="upi",
                provider="stubpay",
                idempotency_key="life-cap-1",
            ).order
            order_id = order.id
            session.commit()

        with Session(pg_concurrency_engine) as session:
            cap1 = capture_order_reservations(session, order_id=order_id)
            cap2 = capture_order_reservations(session, order_id=order_id)
            session.commit()
            assert (cap1.captured_count, cap1.already_resolved) == (1, False)
            assert (cap2.captured_count, cap2.already_resolved) == (0, True)

        with Session(pg_concurrency_engine) as session:
            bal = session.get(InventoryBalance, variant_id)
            assert bal is not None
            assert (bal.on_hand, bal.reserved) == (7, 0)

            with pytest.raises(InvalidStateTransitionError):
                release_order_reservations(session, order_id=order_id)
            session.rollback()

        with Session(pg_concurrency_engine) as session:
            transition_order_status(session, order_id=order_id, to_status="confirmed")
            cancel_order(
                session,
                order_id=order_id,
                actor_user_id=user_id,
                reason="Customer requested cancellation",
            )
            session.commit()

        with Session(pg_concurrency_engine) as session:
            bal = session.get(InventoryBalance, variant_id)
            assert bal is not None
            assert (bal.on_hand, bal.reserved) == (10, 0)

            restock_moves = list(
                session.scalars(
                    select(InventoryMovement).where(
                        InventoryMovement.reference_id == order_id,
                        InventoryMovement.movement_type == "restock",
                    )
                )
            )
            assert len(restock_moves) == 1
            assert restock_moves[0].delta_on_hand == 3
            assert restock_moves[0].delta_reserved == 0

            # Second cancellation fails and never double-restocks.
            with pytest.raises(InvalidStateTransitionError):
                cancel_order(
                    session,
                    order_id=order_id,
                    actor_user_id=user_id,
                    reason="Second cancel attempt",
                )
            session.rollback()

        # Release idempotency on pending_payment order.
        scope.seed_cart(user_id=user_id, items=[(variant_id, 4)])
        with Session(pg_concurrency_engine) as session:
            order2 = create_order_from_cart(
                session,
                user_id=user_id,
                address_id=addr_id,
                payment_method="upi",
                idempotency_key="life-rel-1",
            ).order
            order2_id = order2.id
            session.commit()

        with Session(pg_concurrency_engine) as session:
            rel1 = release_order_reservations(session, order_id=order2_id)
            rel2 = release_order_reservations(session, order_id=order2_id)
            session.commit()
            assert (rel1.released_count, rel1.already_resolved) == (1, False)
            assert (rel2.released_count, rel2.already_resolved) == (0, True)

            rel_moves = list(
                session.scalars(
                    select(InventoryMovement).where(
                        InventoryMovement.reference_id == order2_id,
                        InventoryMovement.movement_type == "release",
                    )
                )
            )
            assert len(rel_moves) == 1
            assert rel_moves[0].delta_reserved == -4
    finally:
        scope.cleanup()


def test_expiry_scopes_pending_payment_syncs_attempts_and_blocks_late_capture(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    provider = f"prov-{uuid.uuid4().hex[:8]}"
    scope.event_providers.append(provider)
    try:
        customer_id, addr_id = scope.create_user_with_address(role="customer")
        admin_id, _ = scope.create_user_with_address(role="admin")
        v_online = scope.create_variant_with_balance(on_hand=10, reserved=0)
        v_cod = scope.create_variant_with_balance(on_hand=10, reserved=0)
        t0 = datetime(2026, 12, 5, 10, 0, 0, tzinfo=UTC)

        scope.seed_cart(user_id=customer_id, items=[(v_online, 2)])
        with Session(pg_concurrency_engine) as session:
            online_order = create_order_from_cart(
                session,
                user_id=customer_id,
                address_id=addr_id,
                payment_method="upi",
                provider=provider,
                idempotency_key="exp-online-1",
                now=t0,
            ).order
            online_order_id = online_order.id
            online_attempt_id = session.scalar(
                select(PaymentAttempt.id).where(PaymentAttempt.order_id == online_order_id)
            )
            assert online_attempt_id is not None
            session.commit()

        # Authorize the online payment before expiry so PaymentAttempt is in 'authorized'.
        with Session(pg_concurrency_engine) as session:
            auth_res = process_payment_webhook(
                session,
                provider=provider,
                provider_event_id=f"evt-auth-{uuid.uuid4().hex[:6]}",
                event_type="payment.authorized",
                payload={"step": "authorized"},
                payment_attempt_id=online_attempt_id,
                now=t0 + timedelta(minutes=2),
            )
            session.commit()
            assert auth_res.applied is True

        # Create a confirmed COD order whose active reservation must NOT be expired at 16 minutes.
        scope.seed_cart(user_id=customer_id, items=[(v_cod, 3)])
        with Session(pg_concurrency_engine) as session:
            cod_order = create_order_from_cart(
                session,
                user_id=customer_id,
                address_id=addr_id,
                payment_method="cod",
                idempotency_key="exp-cod-1",
                now=t0,
            ).order
            cod_order_id = cod_order.id
            session.commit()

        # Expire stale reservations at t0 + 16 minutes.
        with Session(pg_concurrency_engine) as session:
            expired_count = expire_stale_reservations(session, now=t0 + timedelta(minutes=16))
            # Repeated expiry is an idempotent no-op.
            second_count = expire_stale_reservations(session, now=t0 + timedelta(minutes=17))
            session.commit()
            assert expired_count == 1
            assert second_count == 0

        with Session(pg_concurrency_engine) as session:
            refreshed_online = session.get(Order, online_order_id)
            refreshed_attempt = session.get(PaymentAttempt, online_attempt_id)
            online_res = session.scalar(
                select(InventoryReservation).where(
                    InventoryReservation.order_id == online_order_id
                )
            )
            online_bal = session.get(InventoryBalance, v_online)
            assert refreshed_online is not None
            assert refreshed_attempt is not None
            assert online_res is not None
            assert online_bal is not None
            assert refreshed_online.status == "failed"
            assert refreshed_online.payment_status == "failed"
            assert refreshed_attempt.status == "failed"
            assert online_res.status == "expired"
            assert (online_bal.on_hand, online_bal.reserved) == (10, 0)

            # Late capture_order_reservations & late payment.captured webhook fail cleanly.
            with pytest.raises(ReservationExpiredError):
                capture_order_reservations(
                    session,
                    order_id=online_order_id,
                    now=t0 + timedelta(minutes=18),
                )
            session.rollback()

        with Session(pg_concurrency_engine) as session:
            with pytest.raises(ReservationExpiredError):
                process_payment_webhook(
                    session,
                    provider=provider,
                    provider_event_id=f"evt-late-cap-{uuid.uuid4().hex[:6]}",
                    event_type="payment.captured",
                    payload={"late": True},
                    payment_attempt_id=online_attempt_id,
                    now=t0 + timedelta(minutes=18),
                )
            session.rollback()

        with Session(pg_concurrency_engine) as session:
            online_bal_after = session.get(InventoryBalance, v_online)
            assert online_bal_after is not None
            assert (online_bal_after.on_hand, online_bal_after.reserved) == (10, 0)

            # COD order stayed active past 15 min and capture_cod_payment succeeds.
            cod_res = session.scalar(
                select(InventoryReservation).where(
                    InventoryReservation.order_id == cod_order_id
                )
            )
            assert cod_res is not None
            assert cod_res.status == "active"

            captured_cod = capture_cod_payment(
                session,
                order_id=cod_order_id,
                actor_user_id=admin_id,
                reason="Cash collected after 20 mins",
                now=t0 + timedelta(minutes=20),
            )
            session.commit()
            assert captured_cod.payment_status == "captured"

            cod_bal = session.get(InventoryBalance, v_cod)
            assert cod_bal is not None
            assert (cod_bal.on_hand, cod_bal.reserved) == (7, 0)
    finally:
        scope.cleanup()


# ---------------------------------------------------------------------------
# 4. Concurrent Webhook Deduplication & Expiry vs Webhook / Cancel Races
# ---------------------------------------------------------------------------


def test_concurrent_webhook_deduplication_exact_single_application(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    provider = f"dedup-pay-{uuid.uuid4().hex[:8]}"
    scope.event_providers.append(provider)
    try:
        user_id, addr_id = scope.create_user_with_address()
        variant_id = scope.create_variant_with_balance(on_hand=10, reserved=0)
        scope.seed_cart(user_id=user_id, items=[(variant_id, 2)])

        t0 = datetime(2026, 12, 5, 10, 0, 0, tzinfo=UTC)
        prov_order_id = f"po-{uuid.uuid4().hex[:10]}"
        with Session(pg_concurrency_engine) as session:
            order = create_order_from_cart(
                session,
                user_id=user_id,
                address_id=addr_id,
                payment_method="upi",
                provider=provider,
                idempotency_key="wh-dedup-1",
                now=t0,
            ).order
            attempt = session.scalar(
                select(PaymentAttempt).where(PaymentAttempt.order_id == order.id)
            )
            assert attempt is not None
            attempt.provider_order_id = prov_order_id
            order_id = order.id
            session.commit()

        event_id = f"evt-cap-{uuid.uuid4().hex[:8]}"
        worker_count = 8
        barrier = threading.Barrier(worker_count)

        def deliver_webhook() -> tuple[bool, bool]:
            with Session(pg_concurrency_engine) as session:
                barrier.wait(timeout=15)
                res = process_payment_webhook(
                    session,
                    provider=provider,
                    provider_event_id=event_id,
                    event_type="payment.captured",
                    payload={"provider_order_id": prov_order_id},
                    provider_order_id=prov_order_id,
                    amount_minor=30000,
                    currency="INR",
                    now=t0 + timedelta(minutes=1),
                )
                session.commit()
                return res.applied, res.deduplicated

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            outcomes = list(executor.map(lambda _: deliver_webhook(), range(worker_count)))

        assert outcomes.count((True, False)) == 1
        assert outcomes.count((False, True)) == worker_count - 1

        with Session(pg_concurrency_engine) as session:
            bal = session.get(InventoryBalance, variant_id)
            assert bal is not None
            assert (bal.on_hand, bal.reserved) == (8, 0)

            capture_moves = list(
                session.scalars(
                    select(InventoryMovement).where(
                        InventoryMovement.reference_id == order_id,
                        InventoryMovement.movement_type == "capture",
                    )
                )
            )
            assert len(capture_moves) == 1

            status_events = list(
                session.scalars(
                    select(OrderStatusEvent).where(OrderStatusEvent.order_id == order_id)
                )
            )
            assert [(e.from_status, e.to_status) for e in status_events] == [
                (None, "pending_payment"),
                ("pending_payment", "confirmed"),
            ]
    finally:
        scope.cleanup()


def test_concurrent_expiry_vs_webhook_and_cod_cancel_races_zero_deadlocks(
    pg_concurrency_engine: Engine,
) -> None:
    scope = _CommittedScope(pg_concurrency_engine)
    provider = f"race-pay-{uuid.uuid4().hex[:8]}"
    scope.event_providers.append(provider)
    try:
        customer_id, addr_id = scope.create_user_with_address(role="customer")
        admin_id, _ = scope.create_user_with_address(role="admin")
        v_race = scope.create_variant_with_balance(on_hand=10, reserved=0)
        v_cod = scope.create_variant_with_balance(on_hand=10, reserved=0)
        t0 = datetime(2026, 12, 5, 10, 0, 0, tzinfo=UTC)

        # Race 1: pending_payment order exactly at expiry boundary vs payment.captured webhook.
        scope.seed_cart(user_id=customer_id, items=[(v_race, 3)])
        with Session(pg_concurrency_engine) as session:
            race_order = create_order_from_cart(
                session,
                user_id=customer_id,
                address_id=addr_id,
                payment_method="upi",
                provider=provider,
                idempotency_key="race-exp-wh",
                now=t0,
            ).order
            race_order_id = race_order.id
            race_attempt_id = session.scalar(
                select(PaymentAttempt.id).where(PaymentAttempt.order_id == race_order_id)
            )
            assert race_attempt_id is not None
            session.commit()

        barrier1 = threading.Barrier(2)

        def run_expiry() -> str:
            with Session(pg_concurrency_engine) as session:
                barrier1.wait(timeout=15)
                count = expire_stale_reservations(
                    session,
                    order_id=race_order_id,
                    now=t0 + timedelta(minutes=16),
                )
                session.commit()
                return f"expired:{count}"

        def run_capture_webhook() -> str:
            with Session(pg_concurrency_engine) as session:
                barrier1.wait(timeout=15)
                try:
                    process_payment_webhook(
                        session,
                        provider=provider,
                        provider_event_id=f"evt-race-{uuid.uuid4().hex[:6]}",
                        event_type="payment.captured",
                        payload={},
                        payment_attempt_id=race_attempt_id,
                        now=t0 + timedelta(minutes=10),
                    )
                    session.commit()
                    return "captured"
                except (ReservationExpiredError, InvalidStateTransitionError):
                    session.rollback()
                    return "rejected"

        with ThreadPoolExecutor(max_workers=2) as executor:
            f_exp = executor.submit(run_expiry)
            f_wh = executor.submit(run_capture_webhook)
            r_exp = f_exp.result()
            r_wh = f_wh.result()

        assert {r_exp, r_wh} in (
            {"expired:1", "rejected"},
            {"expired:0", "captured"},
        )

        with Session(pg_concurrency_engine) as session:
            bal = session.get(InventoryBalance, v_race)
            assert bal is not None
            assert bal.reserved == 0
            if r_wh == "captured":
                assert bal.on_hand == 7
            else:
                assert bal.on_hand == 10

        # Race 2: COD capture_cod_payment vs cancel_order (Order lock first -> zero deadlocks).
        scope.seed_cart(user_id=customer_id, items=[(v_cod, 2)])
        with Session(pg_concurrency_engine) as session:
            cod_order = create_order_from_cart(
                session,
                user_id=customer_id,
                address_id=addr_id,
                payment_method="cod",
                idempotency_key="race-cod-cancel",
                now=t0,
            ).order
            cod_order_id = cod_order.id
            session.commit()

        barrier2 = threading.Barrier(2)

        def run_cod_capture() -> str:
            with Session(pg_concurrency_engine) as session:
                barrier2.wait(timeout=15)
                try:
                    capture_cod_payment(
                        session,
                        order_id=cod_order_id,
                        actor_user_id=admin_id,
                        reason="Delivered COD",
                        now=t0 + timedelta(minutes=25),
                    )
                    session.commit()
                    return "captured"
                except InvalidStateTransitionError:
                    session.rollback()
                    return "capture_rejected"

        def run_cod_cancel() -> str:
            with Session(pg_concurrency_engine) as session:
                barrier2.wait(timeout=15)
                cancel_order(
                    session,
                    order_id=cod_order_id,
                    actor_user_id=customer_id,
                    reason="Cancel race",
                    now=t0 + timedelta(minutes=25),
                )
                session.commit()
                return "cancelled"

        with ThreadPoolExecutor(max_workers=2) as executor:
            f_cap = executor.submit(run_cod_capture)
            f_can = executor.submit(run_cod_cancel)
            res_cap = f_cap.result()
            res_can = f_can.result()

        assert res_can == "cancelled"
        assert res_cap in {"captured", "capture_rejected"}

        with Session(pg_concurrency_engine) as session:
            cod_bal = session.get(InventoryBalance, v_cod)
            cod_final = session.get(Order, cod_order_id)
            assert cod_bal is not None
            assert cod_final is not None
            assert cod_final.status == "cancelled"
            # Whether capture ran before cancel (captured then restocked) or after (released),
            # net balance reconciles back to on_hand=10, reserved=0.
            assert (cod_bal.on_hand, cod_bal.reserved) == (10, 0)
    finally:
        scope.cleanup()
