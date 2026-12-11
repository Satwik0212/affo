"""Unit and domain-service tests for S5 state machines, cancellations, COD capture, and TTLs."""

import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import (
    AuthorizationError,
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    ReservationExpiredError,
    ValidationDomainError,
)
from app.models import (
    Address,
    Cart,
    CartItem,
    Category,
    InventoryBalance,
    InventoryMovement,
    InventoryReservation,
    Order,
    OrderStatusEvent,
    PaymentAttempt,
    Product,
    ProductVariant,
    User,
)
from app.services.checkout import (
    compute_request_hash,
    create_checkout_quote,
    create_order_from_cart,
)
from app.services.orders import (
    ALLOWED_ORDER_TRANSITIONS,
    CANCELLABLE_ORDER_STATUSES,
    ORDER_STATUSES,
    cancel_order,
    transition_order_status,
)
from app.services.payments import (
    ALLOWED_PAYMENT_TRANSITIONS,
    PAYMENT_STATUSES,
    capture_cod_payment,
    process_payment_webhook,
    validate_payment_transition,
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
            "TEST_DATABASE_URL is not configured; skipping PostgreSQL service unit tests."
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


def _seed_user_and_address(
    session: Session,
    *,
    role: str = "customer",
    status: str = "active",
) -> tuple[User, Address]:
    user = User(
        name="Test User",
        phone=f"+9196{uuid.uuid4().int % 100_000_000:08d}",
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaA",
        role=role,
        status=status,
    )
    session.add(user)
    session.flush()

    address = Address(
        user_id=user.id,
        recipient_name="Test User",
        phone=user.phone,
        line1="12 Farm Road",
        locality="Whitefield",
        city="Bengaluru",
        pincode="560066",
        is_default=True,
    )
    from app.models.serviceability import ServiceablePincode

    if (
        session.scalar(
            select(ServiceablePincode).where(ServiceablePincode.pincode == "560066")
        )
        is None
    ):
        session.add(
            ServiceablePincode(
                pincode="560066",
                city="Bengaluru",
                state="Karnataka",
                is_active=True,
                min_order_minor=0,
                delivery_fee_minor=0,
            )
        )
    session.add(address)
    session.flush()
    return user, address


def _seed_variant(
    session: Session,
    *,
    price_minor: int = 12500,
    on_hand: int | None = 10,
    reserved: int = 0,
    is_active: bool = True,
    product_status: str = "active",
    category_active: bool = True,
) -> ProductVariant:
    category = Category(
        name="Organic Produce",
        slug=f"cat-{uuid.uuid4().hex[:8]}",
        is_active=category_active,
    )
    session.add(category)
    session.flush()

    product = Product(
        category_id=category.id,
        name="Farm Spinach",
        slug=f"prod-{uuid.uuid4().hex[:8]}",
        status=product_status,
    )
    session.add(product)
    session.flush()

    variant = ProductVariant(
        product_id=product.id,
        sku=f"SKU-{uuid.uuid4().hex[:8].upper()}",
        label="250 g Bunch",
        unit=f"u-{uuid.uuid4().hex[:6]}",
        price_minor=price_minor,
        is_active=is_active,
    )
    session.add(variant)
    session.flush()

    if on_hand is not None:
        session.add(
            InventoryBalance(
                variant_id=variant.id,
                on_hand=on_hand,
                reserved=reserved,
            )
        )
        session.flush()
    return variant


def _add_to_cart(session: Session, *, user_id: uuid.UUID, variant_id: uuid.UUID, qty: int) -> None:
    cart = session.scalar(select(Cart).where(Cart.user_id == user_id))
    if cart is None:
        cart = Cart(user_id=user_id)
        session.add(cart)
        session.flush()
    session.add(CartItem(cart_id=cart.id, variant_id=variant_id, quantity=qty))
    session.flush()


# ---------------------------------------------------------------------------
# 1. Pure Unit Tests: State-Machine Graphs, Settings TTLs & Hashing
# ---------------------------------------------------------------------------


def test_order_state_machine_definitions_are_exhaustive() -> None:
    expected_statuses = {
        "pending_payment",
        "confirmed",
        "processing",
        "packed",
        "out_for_delivery",
        "delivered",
        "cancelled",
        "failed",
    }
    assert ORDER_STATUSES == expected_statuses
    assert set(ALLOWED_ORDER_TRANSITIONS.keys()) == expected_statuses
    assert CANCELLABLE_ORDER_STATUSES == {"pending_payment", "confirmed", "processing"}

    expected_graph = {
        "pending_payment": {"confirmed", "cancelled", "failed"},
        "confirmed": {"processing", "packed", "cancelled"},
        "processing": {"packed", "cancelled"},
        "packed": {"out_for_delivery"},
        "out_for_delivery": {"delivered"},
        "delivered": set(),
        "cancelled": set(),
        "failed": set(),
    }
    for src, targets in expected_graph.items():
        assert ALLOWED_ORDER_TRANSITIONS[src] == frozenset(targets)
        for dst in ORDER_STATUSES:
            if dst in targets:
                assert dst in ALLOWED_ORDER_TRANSITIONS[src]
            else:
                assert dst not in ALLOWED_ORDER_TRANSITIONS[src]


def test_payment_state_machine_exhaustive_legal_and_illegal_transitions() -> None:
    expected_statuses = {
        "pending",
        "authorized",
        "captured",
        "failed",
        "cod_pending",
        "refunded",
        "partially_refunded",
    }
    assert PAYMENT_STATUSES == expected_statuses
    assert set(ALLOWED_PAYMENT_TRANSITIONS.keys()) == expected_statuses

    expected_graph = {
        "pending": {"authorized", "captured", "failed"},
        "authorized": {"captured", "failed"},
        "cod_pending": {"captured", "failed"},
        "captured": {"refunded", "partially_refunded"},
        "partially_refunded": {"refunded", "partially_refunded"},
        "failed": set(),
        "refunded": set(),
    }
    for src in PAYMENT_STATUSES:
        for dst in PAYMENT_STATUSES:
            if dst in expected_graph[src]:
                validate_payment_transition(src, dst)
            else:
                with pytest.raises(InvalidStateTransitionError):
                    validate_payment_transition(src, dst)

    with pytest.raises(InvalidStateTransitionError):
        validate_payment_transition("unknown", "captured")
    with pytest.raises(InvalidStateTransitionError):
        validate_payment_transition("pending", "unknown")


def test_settings_ttl_defaults_and_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("INVENTORY_RESERVATION_TTL_MINUTES", raising=False)
    monkeypatch.delenv("CHECKOUT_QUOTE_TTL_MINUTES", raising=False)
    monkeypatch.delenv("IDEMPOTENCY_TTL_HOURS", raising=False)

    defaults = Settings(_env_file=None)
    assert defaults.inventory_reservation_ttl_minutes == 15
    assert defaults.checkout_quote_ttl_minutes == 10
    assert defaults.idempotency_ttl_hours == 24
    assert defaults.reservation_ttl == timedelta(minutes=15)
    assert defaults.quote_ttl == timedelta(minutes=10)
    assert defaults.idempotency_ttl == timedelta(hours=24)

    custom_kwargs = Settings(
        _env_file=None,
        inventory_reservation_ttl_minutes=20,
        checkout_quote_ttl_minutes=5,
        idempotency_ttl_hours=48,
    )
    assert custom_kwargs.reservation_ttl == timedelta(minutes=20)
    assert custom_kwargs.quote_ttl == timedelta(minutes=5)
    assert custom_kwargs.idempotency_ttl == timedelta(hours=48)

    monkeypatch.setenv("INVENTORY_RESERVATION_TTL_MINUTES", "30")
    monkeypatch.setenv("CHECKOUT_QUOTE_TTL_MINUTES", "12")
    monkeypatch.setenv("IDEMPOTENCY_TTL_HOURS", "72")
    env_overridden = Settings(_env_file=None)
    assert env_overridden.inventory_reservation_ttl_minutes == 30
    assert env_overridden.checkout_quote_ttl_minutes == 12
    assert env_overridden.idempotency_ttl_hours == 72
    assert env_overridden.reservation_ttl == timedelta(minutes=30)
    assert env_overridden.quote_ttl == timedelta(minutes=12)
    assert env_overridden.idempotency_ttl == timedelta(hours=72)


def test_compute_request_hash_is_canonical() -> None:
    hash_a = compute_request_hash({"b": 2, "a": 1})
    hash_b = compute_request_hash({"a": 1, "b": 2})
    hash_c = compute_request_hash({"a": 1, "b": 3})
    assert hash_a == hash_b
    assert len(hash_a) == 64
    assert hash_a != hash_c


# ---------------------------------------------------------------------------
# 2. Order Transitions & Cancellation Cutoff Tests (PostgreSQL Service Layer)
# ---------------------------------------------------------------------------


def test_order_legal_transitions_and_audit_events(db_session: Session) -> None:
    user, address = _seed_user_and_address(db_session)
    admin, _ = _seed_user_and_address(db_session, role="admin")
    variant = _seed_variant(db_session, on_hand=10)
    _add_to_cart(db_session, user_id=user.id, variant_id=variant.id, qty=1)

    t0 = datetime(2026, 12, 5, 10, 0, 0, tzinfo=UTC)
    created = create_order_from_cart(
        db_session,
        user_id=user.id,
        address_id=address.id,
        payment_method="upi",
        idempotency_key="legal-path-1",
        now=t0,
    )
    order = created.order
    assert order.status == "pending_payment"
    assert order.payment_status == "pending"

    # Non-cancel transition normalizes whitespace-only reason to None.
    transition_order_status(
        db_session,
        order_id=order.id,
        to_status="confirmed",
        actor_user_id=admin.id,
        reason="   \t  ",
        now=t0 + timedelta(minutes=1),
    )
    transition_order_status(
        db_session,
        order_id=order.id,
        to_status="processing",
        actor_user_id=admin.id,
        reason="Packing started",
        now=t0 + timedelta(minutes=2),
    )
    transition_order_status(
        db_session,
        order_id=order.id,
        to_status="packed",
        actor_user_id=admin.id,
        reason="Packed",
        now=t0 + timedelta(minutes=3),
    )
    transition_order_status(
        db_session,
        order_id=order.id,
        to_status="out_for_delivery",
        actor_user_id=admin.id,
        reason="Dispatched",
        now=t0 + timedelta(minutes=4),
    )
    transition_order_status(
        db_session,
        order_id=order.id,
        to_status="delivered",
        actor_user_id=admin.id,
        reason="Delivered",
        now=t0 + timedelta(minutes=5),
    )

    events = list(
        db_session.scalars(
            select(OrderStatusEvent)
            .where(OrderStatusEvent.order_id == order.id)
            .order_by(OrderStatusEvent.created_at.asc(), OrderStatusEvent.id.asc())
        )
    )
    assert [(e.from_status, e.to_status) for e in events] == [
        (None, "pending_payment"),
        ("pending_payment", "confirmed"),
        ("confirmed", "processing"),
        ("processing", "packed"),
        ("packed", "out_for_delivery"),
        ("out_for_delivery", "delivered"),
    ]
    assert events[1].reason is None
    assert events[2].reason == "Packing started"

    # Terminal state rejects every transition.
    for target in ORDER_STATUSES:
        with pytest.raises(InvalidStateTransitionError):
            transition_order_status(
                db_session,
                order_id=order.id,
                to_status=target,
                actor_user_id=admin.id,
                reason="After delivery",
            )


def test_order_illegal_transitions_matrix(db_session: Session) -> None:
    user, address = _seed_user_and_address(db_session)
    admin, _ = _seed_user_and_address(db_session, role="admin")
    variant = _seed_variant(db_session, on_hand=10)

    for src_status in ORDER_STATUSES:
        for dst_status in ORDER_STATUSES:
            if dst_status in ALLOWED_ORDER_TRANSITIONS[src_status]:
                continue
            order = Order(
                order_number=f"ORD-MAT-{uuid.uuid4().hex[:8].upper()}",
                user_id=user.id,
                status=src_status,
                payment_status="pending",
                payment_method="upi",
                currency="INR",
                subtotal_minor=variant.price_minor,
                total_minor=variant.price_minor,
                amount_due_minor=variant.price_minor,
                address_snapshot={"city": "Bengaluru"},
            )
            db_session.add(order)
            db_session.flush()

            with pytest.raises(InvalidStateTransitionError):
                transition_order_status(
                    db_session,
                    order_id=order.id,
                    to_status=dst_status,
                    actor_user_id=admin.id,
                    reason="Illegal transition test",
                )

    with pytest.raises(ValidationDomainError):
        transition_order_status(
            db_session,
            order_id=uuid.uuid4(),
            to_status="bogus_status",
        )


@pytest.mark.parametrize("cancellable_status", ["pending_payment", "confirmed", "processing"])
def test_cancel_order_allowed_before_packed_with_reason(
    db_session: Session, cancellable_status: str
) -> None:
    user, address = _seed_user_and_address(db_session)
    other_user, _ = _seed_user_and_address(db_session)
    admin, _ = _seed_user_and_address(db_session, role="admin")
    variant = _seed_variant(db_session, on_hand=10)
    _add_to_cart(db_session, user_id=user.id, variant_id=variant.id, qty=2)

    created = create_order_from_cart(
        db_session,
        user_id=user.id,
        address_id=address.id,
        payment_method="upi",
        idempotency_key=f"cancel-ok-{cancellable_status}",
    )
    order = created.order
    if cancellable_status in {"confirmed", "processing"}:
        transition_order_status(
            db_session, order_id=order.id, to_status="confirmed", actor_user_id=admin.id
        )
    if cancellable_status == "processing":
        transition_order_status(
            db_session, order_id=order.id, to_status="processing", actor_user_id=admin.id
        )

    # Empty or whitespace-only reason is rejected.
    for bad_reason in ("", "   ", "\t\n"):
        with pytest.raises(ValidationDomainError):
            cancel_order(
                db_session,
                order_id=order.id,
                actor_user_id=user.id,
                reason=bad_reason,
            )

    # Another non-admin user cannot cancel someone else's order.
    with pytest.raises(AuthorizationError):
        cancel_order(
            db_session,
            order_id=order.id,
            actor_user_id=other_user.id,
            reason="Not my order",
        )

    cancelled = cancel_order(
        db_session,
        order_id=order.id,
        actor_user_id=user.id,
        reason="  Changed my mind  ",
    )
    assert cancelled.status == "cancelled"
    assert cancelled.cancellation_reason == "Changed my mind"

    balance = db_session.get(InventoryBalance, variant.id)
    assert balance is not None
    assert balance.on_hand == 10
    assert balance.reserved == 0

    # transition_order_status directly to cancelled also rejects empty/whitespace reason.
    order2 = Order(
        order_number=f"ORD-CREASON-{uuid.uuid4().hex[:8].upper()}",
        user_id=user.id,
        status="pending_payment",
        payment_status="pending",
        payment_method="upi",
        currency="INR",
        subtotal_minor=100,
        total_minor=100,
        amount_due_minor=100,
        address_snapshot={"city": "Bengaluru"},
    )
    db_session.add(order2)
    db_session.flush()
    for bad_reason in (None, "", "   "):
        with pytest.raises(ValidationDomainError):
            transition_order_status(
                db_session,
                order_id=order2.id,
                to_status="cancelled",
                actor_user_id=user.id,
                reason=bad_reason,
            )


@pytest.mark.parametrize(
    "blocked_status",
    ["packed", "out_for_delivery", "delivered", "cancelled", "failed"],
)
def test_cancel_order_rejected_at_or_after_packed_and_terminal(
    db_session: Session, blocked_status: str
) -> None:
    user, _ = _seed_user_and_address(db_session)
    admin, _ = _seed_user_and_address(db_session, role="admin")
    order = Order(
        order_number=f"ORD-BLK-{uuid.uuid4().hex[:8].upper()}",
        user_id=user.id,
        status=blocked_status,
        payment_status="captured" if blocked_status != "failed" else "failed",
        payment_method="upi",
        currency="INR",
        subtotal_minor=1000,
        total_minor=1000,
        amount_due_minor=1000,
        address_snapshot={"city": "Bengaluru"},
    )
    db_session.add(order)
    db_session.flush()

    with pytest.raises(InvalidStateTransitionError):
        cancel_order(
            db_session,
            order_id=order.id,
            actor_user_id=user.id,
            reason="Too late to cancel",
        )
    with pytest.raises(InvalidStateTransitionError):
        cancel_order(
            db_session,
            order_id=order.id,
            actor_user_id=admin.id,
            reason="Admin also blocked at/after packed",
            is_admin=True,
        )


# ---------------------------------------------------------------------------
# 3. COD Initial State & Admin Capture Rules
# ---------------------------------------------------------------------------


def test_cod_initial_state_and_admin_only_capture_rules(db_session: Session) -> None:
    customer, address = _seed_user_and_address(db_session, role="customer")
    inactive_admin, _ = _seed_user_and_address(db_session, role="admin", status="suspended")
    admin, _ = _seed_user_and_address(db_session, role="admin", status="active")
    variant = _seed_variant(db_session, price_minor=20000, on_hand=8)
    _add_to_cart(db_session, user_id=customer.id, variant_id=variant.id, qty=3)

    t0 = datetime(2026, 12, 5, 9, 0, 0, tzinfo=UTC)
    cod_result = create_order_from_cart(
        db_session,
        user_id=customer.id,
        address_id=address.id,
        payment_method="COD",
        idempotency_key="cod-order-1",
        now=t0,
    )
    order = cod_result.order
    assert order.status == "confirmed"
    assert order.payment_status == "cod_pending"
    assert order.payment_method == "cod"

    # Non-admin and inactive admin cannot capture COD.
    with pytest.raises(AuthorizationError):
        capture_cod_payment(
            db_session,
            order_id=order.id,
            actor_user_id=customer.id,
            reason="Collected cash",
        )
    with pytest.raises(AuthorizationError):
        capture_cod_payment(
            db_session,
            order_id=order.id,
            actor_user_id=inactive_admin.id,
            reason="Collected cash",
        )

    # Empty / whitespace reason rejected.
    for bad_reason in ("", "   ", "\n"):
        with pytest.raises(ValidationDomainError):
            capture_cod_payment(
                db_session,
                order_id=order.id,
                actor_user_id=admin.id,
                reason=bad_reason,
            )

    # Admin capture succeeds even well past the 15-minute reservation TTL (enforce_expiry=False).
    capture_time = t0 + timedelta(hours=2)
    captured_order = capture_cod_payment(
        db_session,
        order_id=order.id,
        actor_user_id=admin.id,
        reason="  Cash collected at doorstep  ",
        now=capture_time,
    )
    assert captured_order.payment_status == "captured"

    attempt = db_session.scalar(select(PaymentAttempt).where(PaymentAttempt.order_id == order.id))
    assert attempt is not None
    assert attempt.status == "captured"
    assert attempt.payment_action == {
        "captured_by": str(admin.id),
        "captured_at": capture_time.isoformat(),
        "reason": "Cash collected at doorstep",
    }

    cod_event = db_session.scalar(
        select(OrderStatusEvent)
        .where(OrderStatusEvent.order_id == order.id)
        .order_by(OrderStatusEvent.created_at.desc(), OrderStatusEvent.id.desc())
    )
    assert cod_event is not None
    assert cod_event.actor_user_id == admin.id
    assert cod_event.reason == "COD payment captured: Cash collected at doorstep"
    assert cod_event.created_at == capture_time

    reservation = db_session.scalar(
        select(InventoryReservation).where(InventoryReservation.order_id == order.id)
    )
    assert reservation is not None
    assert reservation.status == "active" or reservation.status == "captured"
    assert reservation.status == "captured"

    balance = db_session.get(InventoryBalance, variant.id)
    assert balance is not None
    assert balance.on_hand == 5
    assert balance.reserved == 0

    movements = list(
        db_session.scalars(
            select(InventoryMovement).where(InventoryMovement.reference_id == order.id)
        )
    )
    assert [m.movement_type for m in movements] == ["reserve", "capture"]

    # Already-captured COD order rejects a second capture.
    with pytest.raises(InvalidStateTransitionError):
        capture_cod_payment(
            db_session,
            order_id=order.id,
            actor_user_id=admin.id,
            reason="Duplicate capture",
        )


def test_cod_capture_rejects_non_cod_and_cancelled_orders(db_session: Session) -> None:
    customer, address = _seed_user_and_address(db_session, role="customer")
    admin, _ = _seed_user_and_address(db_session, role="admin", status="active")
    variant = _seed_variant(db_session, on_hand=10)

    _add_to_cart(db_session, user_id=customer.id, variant_id=variant.id, qty=1)
    online_order = create_order_from_cart(
        db_session,
        user_id=customer.id,
        address_id=address.id,
        payment_method="upi",
        idempotency_key="non-cod-1",
    ).order
    with pytest.raises(InvalidStateTransitionError):
        capture_cod_payment(
            db_session,
            order_id=online_order.id,
            actor_user_id=admin.id,
            reason="Cannot capture online order as COD",
        )

    _add_to_cart(db_session, user_id=customer.id, variant_id=variant.id, qty=1)
    cod_order = create_order_from_cart(
        db_session,
        user_id=customer.id,
        address_id=address.id,
        payment_method="cod",
        idempotency_key="cancelled-cod-1",
    ).order
    cancel_order(
        db_session,
        order_id=cod_order.id,
        actor_user_id=customer.id,
        reason="Cancelled before delivery",
    )
    with pytest.raises(InvalidStateTransitionError):
        capture_cod_payment(
            db_session,
            order_id=cod_order.id,
            actor_user_id=admin.id,
            reason="Cannot capture cancelled COD order",
        )


# ---------------------------------------------------------------------------
# 4. Quote Edge Cases & Webhook Validation Tests
# ---------------------------------------------------------------------------


def test_checkout_quote_missing_cart_missing_balance_and_order_quote_guards(
    db_session: Session,
) -> None:
    user, address = _seed_user_and_address(db_session)
    other_user, other_address = _seed_user_and_address(db_session)

    # Missing Cart row -> ValidationDomainError.
    with pytest.raises(ValidationDomainError, match="Cart is empty"):
        create_checkout_quote(db_session, user_id=user.id, address_id=address.id)

    # Empty Cart (0 items) -> ValidationDomainError.
    cart = Cart(user_id=user.id)
    db_session.add(cart)
    db_session.flush()
    with pytest.raises(ValidationDomainError, match="Cart is empty"):
        create_checkout_quote(db_session, user_id=user.id, address_id=address.id)

    # Missing InventoryBalance row -> treated as 0 available stock in issues.
    no_balance_variant = _seed_variant(db_session, price_minor=15000, on_hand=None)
    inactive_variant = _seed_variant(db_session, price_minor=5000, on_hand=10, is_active=False)
    db_session.add_all(
        [
            CartItem(cart_id=cart.id, variant_id=no_balance_variant.id, quantity=2),
            CartItem(cart_id=cart.id, variant_id=inactive_variant.id, quantity=1),
        ]
    )
    db_session.flush()

    t0 = datetime(2026, 12, 5, 11, 0, 0, tzinfo=UTC)
    quote = create_checkout_quote(db_session, user_id=user.id, address_id=address.id, now=t0)
    assert quote.expires_at == t0 + timedelta(minutes=10)
    assert quote.subtotal_minor == 35000
    assert quote.total_minor == 35000
    assert quote.amount_due_minor == 35000
    assert len(quote.issues) == 2
    assert any("available 0" in issue for issue in quote.issues)
    assert any("inactive" in issue for issue in quote.issues)
    assert db_session.scalars(select(InventoryReservation)).all() == []

    # create_order_from_cart with missing quote_id -> NotFoundError.
    with pytest.raises(NotFoundError):
        create_order_from_cart(
            db_session,
            user_id=user.id,
            address_id=address.id,
            payment_method="upi",
            idempotency_key="missing-quote-key",
            quote_id=uuid.uuid4(),
        )

    # create_order_from_cart with foreign quote_id -> AuthorizationError.
    _add_to_cart(
        db_session,
        user_id=other_user.id,
        variant_id=_seed_variant(db_session, on_hand=5).id,
        qty=1,
    )
    with pytest.raises(AuthorizationError):
        create_order_from_cart(
            db_session,
            user_id=other_user.id,
            address_id=other_address.id,
            payment_method="upi",
            idempotency_key="foreign-quote-key",
            quote_id=quote.id,
        )

    # Expired quote_id -> ConflictError.
    with pytest.raises(ConflictError, match="expired"):
        create_order_from_cart(
            db_session,
            user_id=user.id,
            address_id=address.id,
            payment_method="upi",
            idempotency_key="expired-quote-key",
            quote_id=quote.id,
            now=t0 + timedelta(minutes=10),
        )


def test_webhook_input_and_state_validation_guards(db_session: Session) -> None:
    user, address = _seed_user_and_address(db_session)
    variant = _seed_variant(db_session, price_minor=10000, on_hand=10)
    db_session.commit()

    # Missing both payment_attempt_id and provider_order_id -> ValidationDomainError.
    with pytest.raises(ValidationDomainError):
        process_payment_webhook(
            db_session,
            provider="stubpay",
            provider_event_id="evt-missing-id-1",
            event_type="payment.authorized",
            payload={"ok": True},
            payment_attempt_id=None,
            provider_order_id="   ",
        )

    # Missing PaymentAttempt -> NotFoundError.
    with pytest.raises(NotFoundError):
        process_payment_webhook(
            db_session,
            provider="stubpay",
            provider_event_id="evt-not-found-1",
            event_type="payment.authorized",
            payload={"ok": True},
            payment_attempt_id=uuid.uuid4(),
        )
    db_session.rollback()

    # payment.authorized on cancelled or failed order -> InvalidStateTransitionError.
    _add_to_cart(db_session, user_id=user.id, variant_id=variant.id, qty=1)
    cancelled_order = create_order_from_cart(
        db_session,
        user_id=user.id,
        address_id=address.id,
        payment_method="upi",
        provider="stubpay",
        idempotency_key="wh-cancelled-order",
    ).order
    cancel_order(
        db_session,
        order_id=cancelled_order.id,
        actor_user_id=user.id,
        reason="Cancelled before auth",
    )
    cancelled_attempt = db_session.scalar(
        select(PaymentAttempt).where(PaymentAttempt.order_id == cancelled_order.id)
    )
    assert cancelled_attempt is not None
    cancelled_attempt_id = cancelled_attempt.id
    db_session.commit()

    with pytest.raises(InvalidStateTransitionError):
        process_payment_webhook(
            db_session,
            provider="stubpay",
            provider_event_id="evt-auth-cancelled",
            event_type="payment.authorized",
            payload={},
            payment_attempt_id=cancelled_attempt_id,
        )
    db_session.rollback()

    # Failed order rejects payment.authorized; live order checks amount mismatch & unsupported evt.
    _add_to_cart(db_session, user_id=user.id, variant_id=variant.id, qty=1)
    failed_order = create_order_from_cart(
        db_session,
        user_id=user.id,
        address_id=address.id,
        payment_method="upi",
        provider="stubpay",
        idempotency_key="wh-failed-order",
    ).order
    transition_order_status(
        db_session,
        order_id=failed_order.id,
        to_status="failed",
        reason="Timed out",
    )
    failed_attempt = db_session.scalar(
        select(PaymentAttempt).where(PaymentAttempt.order_id == failed_order.id)
    )
    assert failed_attempt is not None
    failed_attempt_id = failed_attempt.id
    db_session.commit()

    with pytest.raises(InvalidStateTransitionError):
        process_payment_webhook(
            db_session,
            provider="stubpay",
            provider_event_id="evt-auth-failed",
            event_type="payment.authorized",
            payload={},
            payment_attempt_id=failed_attempt_id,
        )
    db_session.rollback()

    _add_to_cart(db_session, user_id=user.id, variant_id=variant.id, qty=1)
    live_order = create_order_from_cart(
        db_session,
        user_id=user.id,
        address_id=address.id,
        payment_method="upi",
        provider="stubpay",
        idempotency_key="wh-live-order",
    ).order
    live_attempt = db_session.scalar(
        select(PaymentAttempt).where(PaymentAttempt.order_id == live_order.id)
    )
    assert live_attempt is not None
    live_attempt_id = live_attempt.id
    db_session.commit()

    with pytest.raises(ConflictError):
        process_payment_webhook(
            db_session,
            provider="stubpay",
            provider_event_id="evt-bad-amount",
            event_type="payment.authorized",
            payload={},
            payment_attempt_id=live_attempt_id,
            amount_minor=9999,
        )
    db_session.rollback()

    with pytest.raises(ValidationDomainError):
        process_payment_webhook(
            db_session,
            provider="stubpay",
            provider_event_id="evt-unsupported",
            event_type="payment.refunded",
            payload={},
            payment_attempt_id=live_attempt_id,
        )
    db_session.rollback()

    # Also test capture_order_reservations ReservationExpiredError in unit context.
    _add_to_cart(db_session, user_id=user.id, variant_id=variant.id, qty=1)
    t0 = datetime(2026, 12, 5, 12, 0, 0, tzinfo=UTC)
    exp_order = create_order_from_cart(
        db_session,
        user_id=user.id,
        address_id=address.id,
        payment_method="upi",
        provider="stubpay",
        idempotency_key="wh-exp-order",
        now=t0,
    ).order
    exp_attempt = db_session.scalar(
        select(PaymentAttempt).where(PaymentAttempt.order_id == exp_order.id)
    )
    assert exp_attempt is not None
    exp_attempt_id = exp_attempt.id
    db_session.commit()

    with pytest.raises(ReservationExpiredError):
        process_payment_webhook(
            db_session,
            provider="stubpay",
            provider_event_id="evt-late-capture",
            event_type="payment.captured",
            payload={},
            payment_attempt_id=exp_attempt_id,
            now=t0 + timedelta(minutes=16),
        )
    db_session.rollback()


def test_webhook_rejects_cod_orders_and_attempts(db_session: Session) -> None:
    user, address = _seed_user_and_address(db_session)
    variant = _seed_variant(db_session, price_minor=15000, on_hand=10)
    _add_to_cart(db_session, user_id=user.id, variant_id=variant.id, qty=1)

    cod_order = create_order_from_cart(
        db_session,
        user_id=user.id,
        address_id=address.id,
        payment_method="cod",
        idempotency_key="wh-cod-guard-1",
    ).order
    cod_attempt = db_session.scalar(
        select(PaymentAttempt).where(PaymentAttempt.order_id == cod_order.id)
    )
    assert cod_attempt is not None
    cod_order_id = cod_order.id
    cod_attempt_id = cod_attempt.id
    db_session.commit()

    for idx, event_type in enumerate(
        ("payment.captured", "payment.authorized", "payment.failed"),
        start=1,
    ):
        with pytest.raises(InvalidStateTransitionError):
            process_payment_webhook(
                db_session,
                provider="stubpay",
                provider_event_id=f"evt-cod-reject-{idx}",
                event_type=event_type,
                payload={"attempt": idx},
                payment_attempt_id=cod_attempt_id,
            )
        db_session.rollback()

    refreshed_order = db_session.get(Order, cod_order_id)
    refreshed_attempt = db_session.get(PaymentAttempt, cod_attempt_id)
    assert refreshed_order is not None
    assert refreshed_attempt is not None
    assert refreshed_order.payment_status == "cod_pending"
    assert refreshed_attempt.status == "cod_pending"
