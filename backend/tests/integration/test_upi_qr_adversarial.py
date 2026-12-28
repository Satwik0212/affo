"""Adversarial boundary, validation, and concurrency regression tests for upi_qr flow."""

from __future__ import annotations

import threading
import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.models import DeliverySlot, InventoryBalance, InventoryReservation, Order
from app.services import orders as orders_service
from app.services import payments as payments_service
from tests.integration.test_upi_qr_flow import (
    CSRF_HEADERS,
    IMAGEKIT_PRIVATE_KEY,
    IMAGEKIT_PUBLIC_KEY,
    IMAGEKIT_URL_ENDPOINT,
    _configure_upi_qr,
    _create_upi_order,
    _seed_checkout_world,
    _seed_user_and_login,
)
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured; skipping adversarial UPI tests.")
    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")
    engine = create_engine(test_db_url, pool_size=15, max_overflow=15, pool_pre_ping=True)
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


@pytest.mark.parametrize(
    "unicode_utr",
    [
        "१२३४५६७८९०१२",  # Devanagari 12 digits
        "١٢٣٤५६७८९٠१२",  # Arabic-Indic 12 digits
        "１２３４５６７８９０１２",  # Fullwidth 12 digits
    ],
)
def test_upi_utr_rejects_non_ascii_unicode_digits(
    session_factory: sessionmaker[Session],
    unicode_utr: str,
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
        json={"upi_utr": unicode_utr},
        headers=CSRF_HEADERS,
    )
    assert res.status_code == 422, (
        f"Expected 422 for non-ASCII UTR {unicode_utr!r}, got {res.status_code}: {res.text}"
    )


@pytest.mark.parametrize(
    "bad_suffix",
    [
        "%2e%2e/other/proof.png",
        "%2E%2E/other/proof.png",
        "%252e%252e/other/proof.png",
        "%25252e%25252e/other/proof.png",
        "%2e%2e%2fother/proof.png",
        "..\\other\\proof.png",
        "",  # Folder-only URL with no filename
        "?tr=1",  # Folder-only URL with query string
        "#x",  # Folder-only URL with fragment
    ],
)
def test_payment_proof_url_rejects_encoded_traversal_backslash_and_empty_filename(
    session_factory: sessionmaker[Session],
    bad_suffix: str,
) -> None:
    _, admin_client = _seed_user_and_login(session_factory, role="admin")
    _configure_upi_qr(admin_client)
    customer, customer_client = _seed_user_and_login(session_factory, role="customer")
    with session_factory() as db:
        variant, slot = _seed_checkout_world(db)
        db.commit()
        variant_id, slot_id = variant.id, slot.id

    order = _create_upi_order(session_factory, customer, customer_client, variant_id, slot_id)
    bad_url = f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-proofs/{order['id']}/{bad_suffix}"
    res = customer_client.post(
        f"/api/v1/orders/{order['id']}/payment-proof",
        json={"upi_screenshot_url": bad_url},
        headers=CSRF_HEADERS,
    )
    assert res.status_code == 422, (
        f"Expected 422 for proof URL {bad_url!r}, got {res.status_code}: {res.text}"
    )


@pytest.mark.parametrize(
    "bad_admin_qr_url",
    [
        f"{IMAGEKIT_URL_ENDPOINT}/%2e%2e/other/qr.png",
        f"{IMAGEKIT_URL_ENDPOINT}/%2E%2E/other/qr.png",
        f"{IMAGEKIT_URL_ENDPOINT}/%25252e%25252e/other/qr.png",
        f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-qr/..\\other/qr.png",
        "https://ik.imagekit.io",
        "https://ik.imagekit.io/",
        IMAGEKIT_URL_ENDPOINT,
        f"{IMAGEKIT_URL_ENDPOINT}/",
        f"{IMAGEKIT_URL_ENDPOINT}/?tr=1",
    ],
)
def test_admin_upi_qr_url_rejects_encoded_traversal_and_backslash(
    session_factory: sessionmaker[Session],
    bad_admin_qr_url: str,
) -> None:
    _, admin_client = _seed_user_and_login(session_factory, role="admin")
    res = admin_client.put(
        "/api/v1/admin/settings/upi-qr",
        json={"upi_qr_image_url": bad_admin_qr_url},
        headers=CSRF_HEADERS,
    )
    assert res.status_code == 422, (
        f"Expected 422 for admin QR URL {bad_admin_qr_url!r}, got {res.status_code}: {res.text}"
    )


def test_valid_imagekit_nested_subfolders_query_and_fragment_urls_accepted(
    session_factory: sessionmaker[Session],
) -> None:
    _, admin_client = _seed_user_and_login(session_factory, role="admin")
    admin_qr_url = f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-qr/v2/store-qr.png?tr=w-400"
    qr_res = admin_client.put(
        "/api/v1/admin/settings/upi-qr",
        json={"upi_qr_image_url": admin_qr_url},
        headers=CSRF_HEADERS,
    )
    assert qr_res.status_code == 200, qr_res.text
    assert qr_res.json()["upi_qr_image_url"] == admin_qr_url

    customer, customer_client = _seed_user_and_login(session_factory, role="customer")
    with session_factory() as db:
        variant, slot = _seed_checkout_world(db)
        db.commit()
        variant_id, slot_id = variant.id, slot.id

    order = _create_upi_order(session_factory, customer, customer_client, variant_id, slot_id)
    proof_url = (
        f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-proofs/{order['id']}"
        "/nested/sub/proof.webp?tr=1#x"
    )
    res = customer_client.post(
        f"/api/v1/orders/{order['id']}/payment-proof",
        json={"upi_screenshot_url": proof_url},
        headers=CSRF_HEADERS,
    )
    assert res.status_code == 200, res.text
    assert res.json()["upi_screenshot_url"] == proof_url


def test_concurrent_proof_submission_vs_reservation_expiry_is_mutually_exclusive(
    session_factory: sessionmaker[Session],
) -> None:
    _, admin_client = _seed_user_and_login(session_factory, role="admin")
    _configure_upi_qr(admin_client)
    customer, customer_client = _seed_user_and_login(session_factory, role="customer")
    with session_factory() as db:
        variant, slot = _seed_checkout_world(db, on_hand=10, slot_capacity=5)
        db.commit()
        variant_id, slot_id = variant.id, slot.id

    order = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=2
    )
    order_id = uuid.UUID(str(order["id"]))

    boundary_now = datetime.now(UTC)
    with session_factory() as db:
        row = db.get(Order, order_id)
        res = db.scalar(
            select(InventoryReservation).where(InventoryReservation.order_id == order_id)
        )
        assert row is not None and res is not None
        row.reservation_expires_at = boundary_now
        res.expires_at = boundary_now
        db.commit()

    barrier = threading.Barrier(2)
    outcome: dict[str, tuple[str, object]] = {}

    def _submit() -> None:
        with session_factory() as db:
            barrier.wait(timeout=5)
            try:
                updated = payments_service.submit_upi_payment_proof(
                    db,
                    order_id=order_id,
                    actor_user_id=customer.id,
                    upi_utr="987654321012",
                    now=boundary_now - timedelta(milliseconds=1),
                )
                db.commit()
                outcome["submit"] = ("ok", updated.status)
            except Exception as exc:
                db.rollback()
                outcome["submit"] = ("err", type(exc).__name__)

    def _expire() -> None:
        with session_factory() as db:
            barrier.wait(timeout=5)
            try:
                expired_count = orders_service.expire_stale_reservations(
                    db,
                    now=boundary_now + timedelta(milliseconds=1),
                    fail_pending_orders=True,
                )
                db.commit()
                outcome["expire"] = ("ok", expired_count)
            except Exception as exc:
                db.rollback()
                outcome["expire"] = ("err", type(exc).__name__)

    t1 = threading.Thread(target=_submit)
    t2 = threading.Thread(target=_expire)
    t1.start()
    t2.start()
    t1.join(timeout=10)
    t2.join(timeout=10)

    with session_factory() as db:
        row = db.get(Order, order_id)
        bal = db.get(InventoryBalance, variant_id)
        slot_row = db.get(DeliverySlot, slot_id)
        res = db.scalar(
            select(InventoryReservation).where(InventoryReservation.order_id == order_id)
        )
        assert row is not None and bal is not None and slot_row is not None and res is not None
        if row.proof_submitted_at is not None:
            assert outcome["submit"] == ("ok", "pending_payment")
            assert outcome["expire"] == ("ok", 0)
            assert row.status == "pending_payment"
            assert res.status == "active"
            assert bal.reserved == 2
            assert slot_row.reserved_count == 1
        else:
            assert outcome["submit"][0] == "err"
            assert outcome["expire"] == ("ok", 1)
            assert row.status == "failed"
            assert row.payment_status == "failed"
            assert res.status == "expired"
            assert bal.reserved == 0
            assert slot_row.reserved_count == 0


def test_concurrent_admin_upi_confirm_vs_reject_is_mutually_exclusive(
    session_factory: sessionmaker[Session],
) -> None:
    _, admin_client1 = _seed_user_and_login(session_factory, role="admin")
    _, admin_client2 = _seed_user_and_login(session_factory, role="admin")
    _configure_upi_qr(admin_client1)
    customer, customer_client = _seed_user_and_login(session_factory, role="customer")
    with session_factory() as db:
        variant, slot = _seed_checkout_world(db, on_hand=10, slot_capacity=5)
        db.commit()
        variant_id, slot_id = variant.id, slot.id

    order = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=2
    )
    order_id = str(order["id"])
    proof_res = customer_client.post(
        f"/api/v1/orders/{order_id}/payment-proof",
        json={"upi_utr": "123456789012"},
        headers=CSRF_HEADERS,
    )
    assert proof_res.status_code == 200

    barrier = threading.Barrier(2)
    results: dict[str, int] = {}

    def _confirm() -> None:
        barrier.wait(timeout=5)
        res = admin_client1.post(
            f"/api/v1/admin/orders/{order_id}/upi-confirm",
            json={},
            headers=CSRF_HEADERS,
        )
        results["confirm"] = res.status_code

    def _reject() -> None:
        barrier.wait(timeout=5)
        res = admin_client2.post(
            f"/api/v1/admin/orders/{order_id}/upi-reject",
            json={},
            headers=CSRF_HEADERS,
        )
        results["reject"] = res.status_code

    t1 = threading.Thread(target=_confirm)
    t2 = threading.Thread(target=_reject)
    t1.start()
    t2.start()
    t1.join(timeout=10)
    t2.join(timeout=10)

    assert sorted(results.values()) == [200, 409], results
    with session_factory() as db:
        row = db.get(Order, uuid.UUID(order_id))
        bal = db.get(InventoryBalance, variant_id)
        slot_row = db.get(DeliverySlot, slot_id)
        res_row = db.scalar(
            select(InventoryReservation).where(
                InventoryReservation.order_id == uuid.UUID(order_id)
            )
        )
        assert row is not None and bal is not None and slot_row is not None and res_row is not None
        if results["confirm"] == 200:
            assert (row.status, row.payment_status, res_row.status) == (
                "confirmed",
                "captured",
                "captured",
            )
            assert bal.on_hand == 8 and bal.reserved == 0 and slot_row.reserved_count == 1
        else:
            assert (row.status, row.payment_status, res_row.status) == (
                "cancelled",
                "failed",
                "released",
            )
            assert bal.on_hand == 10 and bal.reserved == 0 and slot_row.reserved_count == 0


def test_concurrent_admin_upi_reject_double_call_releases_once(
    session_factory: sessionmaker[Session],
) -> None:
    _, admin_client1 = _seed_user_and_login(session_factory, role="admin")
    _, admin_client2 = _seed_user_and_login(session_factory, role="admin")
    _configure_upi_qr(admin_client1)
    customer, customer_client = _seed_user_and_login(session_factory, role="customer")
    with session_factory() as db:
        variant, slot = _seed_checkout_world(db, on_hand=10, slot_capacity=5)
        db.commit()
        variant_id, slot_id = variant.id, slot.id

    order = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=2
    )
    order_id = str(order["id"])

    barrier = threading.Barrier(2)
    statuses: list[int] = []
    lock = threading.Lock()

    def _reject(client: TestClient) -> None:
        barrier.wait(timeout=5)
        res = client.post(
            f"/api/v1/admin/orders/{order_id}/upi-reject",
            json={},
            headers=CSRF_HEADERS,
        )
        with lock:
            statuses.append(res.status_code)

    t1 = threading.Thread(target=_reject, args=(admin_client1,))
    t2 = threading.Thread(target=_reject, args=(admin_client2,))
    t1.start()
    t2.start()
    t1.join(timeout=10)
    t2.join(timeout=10)

    assert sorted(statuses) == [200, 409]
    with session_factory() as db:
        bal = db.get(InventoryBalance, variant_id)
        slot_row = db.get(DeliverySlot, slot_id)
        assert bal is not None and bal.reserved == 0
        assert slot_row is not None and slot_row.reserved_count == 0


def test_admin_upi_actions_idempotency_replay_and_mismatch(
    session_factory: sessionmaker[Session],
) -> None:
    _, admin_client = _seed_user_and_login(session_factory, role="admin")
    _configure_upi_qr(admin_client)
    customer, customer_client = _seed_user_and_login(session_factory, role="customer")
    with session_factory() as db:
        variant, slot = _seed_checkout_world(db, on_hand=10, slot_capacity=5)
        db.commit()
        variant_id, slot_id = variant.id, slot.id

    ord1 = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=2
    )
    ord2 = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=2
    )

    k_confirm = f"idem-confirm-{uuid.uuid4().hex}"
    c1 = admin_client.post(
        f"/api/v1/admin/orders/{ord1['id']}/upi-confirm",
        json={"reason": "ok"},
        headers={**CSRF_HEADERS, "Idempotency-Key": k_confirm},
    )
    assert c1.status_code == 200
    c1_replay = admin_client.post(
        f"/api/v1/admin/orders/{ord1['id']}/upi-confirm",
        json={"reason": "ok"},
        headers={**CSRF_HEADERS, "Idempotency-Key": k_confirm},
    )
    assert c1_replay.status_code == 200
    assert c1_replay.json()["status"] == "confirmed"
    c1_mismatch = admin_client.post(
        f"/api/v1/admin/orders/{ord1['id']}/upi-confirm",
        json={"reason": "different"},
        headers={**CSRF_HEADERS, "Idempotency-Key": k_confirm},
    )
    assert c1_mismatch.status_code == 409

    k_reject = f"idem-reject-{uuid.uuid4().hex}"
    r1 = admin_client.post(
        f"/api/v1/admin/orders/{ord2['id']}/upi-reject",
        json={"reason": "bad utr"},
        headers={**CSRF_HEADERS, "Idempotency-Key": k_reject},
    )
    assert r1.status_code == 200
    r1_replay = admin_client.post(
        f"/api/v1/admin/orders/{ord2['id']}/upi-reject",
        json={"reason": "bad utr"},
        headers={**CSRF_HEADERS, "Idempotency-Key": k_reject},
    )
    assert r1_replay.status_code == 200
    assert r1_replay.json()["status"] == "cancelled"
    r1_mismatch = admin_client.post(
        f"/api/v1/admin/orders/{ord2['id']}/upi-reject",
        json={"reason": "other"},
        headers={**CSRF_HEADERS, "Idempotency-Key": k_reject},
    )
    assert r1_mismatch.status_code == 409


def test_order_created_before_qr_deletion_preserves_snapshot_and_completes(
    session_factory: sessionmaker[Session],
) -> None:
    _, admin_client = _seed_user_and_login(session_factory, role="admin")
    _configure_upi_qr(admin_client)
    customer, customer_client = _seed_user_and_login(session_factory, role="customer")
    with session_factory() as db:
        variant, slot = _seed_checkout_world(db, on_hand=10, slot_capacity=5)
        db.commit()
        variant_id, slot_id = variant.id, slot.id

    order = _create_upi_order(
        session_factory, customer, customer_client, variant_id, slot_id, quantity=2
    )
    del_res = admin_client.delete("/api/v1/admin/settings/upi-qr", headers=CSRF_HEADERS)
    assert del_res.status_code == 200

    detail_res = customer_client.get(f"/api/v1/orders/{order['id']}")
    assert detail_res.status_code == 200
    expected_qr = f"{IMAGEKIT_URL_ENDPOINT}/annapurna/payment-qr/store-qr.png"
    assert detail_res.json()["payment_action"]["upi_qr_image_url"] == expected_qr

    proof_res = customer_client.post(
        f"/api/v1/orders/{order['id']}/payment-proof",
        json={"upi_utr": "111122223333"},
        headers=CSRF_HEADERS,
    )
    assert proof_res.status_code == 200
    assert proof_res.json()["payment_action"]["upi_qr_image_url"] == expected_qr
    assert proof_res.json()["payment_action"]["upi_utr"] == "111122223333"

    confirm_res = admin_client.post(
        f"/api/v1/admin/orders/{order['id']}/upi-confirm",
        json={},
        headers=CSRF_HEADERS,
    )
    assert confirm_res.status_code == 200
    assert confirm_res.json()["status"] == "confirmed"
    assert confirm_res.json()["payment_status"] == "captured"
    assert confirm_res.json()["payment_action"]["upi_qr_image_url"] == expected_qr
