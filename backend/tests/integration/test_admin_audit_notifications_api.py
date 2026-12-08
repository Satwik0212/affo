"""Live PostgreSQL integration and concurrency tests for F24 audit & admin notifications."""

from __future__ import annotations

import threading
import uuid
from collections.abc import Generator, Iterator
from concurrent.futures import ThreadPoolExecutor

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, delete
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models import AuditEvent, Notification, User
from app.services import audit as audit_service
from app.services import notifications as notifications_service
from scripts.create_owner import ensure_owner_user
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def _f24_pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping live PostgreSQL F24 tests."
        )

    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url, pool_size=8, max_overflow=8)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def _f24_db_session(_f24_pg_engine: Engine) -> Generator[Session, None, None]:
    with _f24_pg_engine.connect() as connection:
        outer_tx = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer_tx.rollback()


def test_live_audit_events_idempotency_filtering_redaction_and_tx_safety(
    _f24_db_session: Session,
) -> None:
    owner_phone = f"+9199{uuid.uuid4().int % 100_000_000:08d}"
    owner_password = f"OwnerPass-{uuid.uuid4().hex[:8]}"
    owner, _ = ensure_owner_user(
        _f24_db_session,
        name="F24 Owner",
        phone=owner_phone,
        email=f"f24-owner-{uuid.uuid4().hex[:6]}@example.com",
        password=owner_password,
    )

    # Idempotent retry does not duplicate audit_events
    ev1 = audit_service.record_audit_event(
        _f24_db_session,
        actor_user_id=owner.id,
        action="inventory.adjusted",
        entity_type="variant",
        entity_id="var-1",
        payload={"delta": 5, "password": "do-not-store-password"},
        request_id="req-f24-1",
        idempotency_key="idem-f24-1",
    )
    ev2 = audit_service.record_audit_event(
        _f24_db_session,
        actor_user_id=owner.id,
        action="inventory.adjusted",
        entity_type="variant",
        entity_id="var-1",
        payload={"delta": 5},
        request_id="req-f24-1",
        idempotency_key="idem-f24-1",
    )
    assert ev1.id == ev2.id
    assert ev1.payload["password"] == "[REDACTED]"

    # Safe recording failure inside savepoint does not roll back caller's user/row
    cust = User(
        name="F24 TxSafe Customer",
        phone=f"+9198{uuid.uuid4().int % 100_000_000:08d}",
        password_hash=hash_password("CustomerSecret123"),
        role="customer",
        status="active",
    )
    _f24_db_session.add(cust)
    _f24_db_session.flush()

    failed_audit = audit_service.record_audit_event_safe(
        _f24_db_session,
        actor_user_id=owner.id,
        action="   ",  # triggers ValidationDomainError inside savepoint
        entity_type="order",
    )
    assert failed_audit is None
    assert _f24_db_session.get(User, cust.id) is not None

    # Second distinct event for pagination
    ev3 = audit_service.record_audit_event(
        _f24_db_session,
        actor_user_id=owner.id,
        action="order.packed",
        entity_type="order",
        entity_id="ord-99",
        payload={"note": "Packed"},
        request_id="req-f24-2",
    )
    assert ev3.id != ev1.id

    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield _f24_db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        # Unauthenticated -> 401
        assert client.get("/api/v1/admin/audit-events").status_code == 401
        assert client.get(f"/api/v1/admin/audit-events/{ev1.id}").status_code == 401

        # Customer -> 403
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"identifier": cust.phone, "password": "CustomerSecret123"},
            ).status_code
            == 200
        )
        assert client.get("/api/v1/admin/audit-events").status_code == 403

        # Admin -> 200 with filtering, pagination, and detail
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"identifier": owner_phone, "password": owner_password},
            ).status_code
            == 200
        )

        p1 = client.get("/api/v1/admin/audit-events?limit=1")
        assert p1.status_code == 200
        assert len(p1.json()["items"]) == 1
        assert p1.json()["has_more"] is True

        filtered = client.get("/api/v1/admin/audit-events?entity_type=order&action=order.packed")
        assert filtered.status_code == 200
        assert len(filtered.json()["items"]) == 1
        assert filtered.json()["items"][0]["request_id"] == "req-f24-2"

        det = client.get(f"/api/v1/admin/audit-events/{ev1.id}")
        assert det.status_code == 200
        assert det.json()["payload"]["password"] == "[REDACTED]"

        assert client.get(f"/api/v1/admin/audit-events/{uuid.uuid4()}").status_code == 404
        assert client.get("/api/v1/admin/audit-events?cursor=bad").status_code == 422


def test_live_admin_notifications_crud_read_unread_and_isolation(
    _f24_db_session: Session,
) -> None:
    admin1_phone = f"+9199{uuid.uuid4().int % 100_000_000:08d}"
    admin2_phone = f"+9199{uuid.uuid4().int % 100_000_000:08d}"
    pw = f"OwnerPass-{uuid.uuid4().hex[:8]}"
    admin1, _ = ensure_owner_user(
        _f24_db_session,
        name="F24 Admin 1",
        phone=admin1_phone,
        email=f"f24-a1-{uuid.uuid4().hex[:6]}@example.com",
        password=pw,
    )
    admin2, _ = ensure_owner_user(
        _f24_db_session,
        name="F24 Admin 2",
        phone=admin2_phone,
        email=f"f24-a2-{uuid.uuid4().hex[:6]}@example.com",
        password=pw,
    )

    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield _f24_db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        assert client.get("/api/v1/admin/notifications").status_code == 401

        assert (
            client.post(
                "/api/v1/auth/login",
                json={"identifier": admin1_phone, "password": pw},
            ).status_code
            == 200
        )

        # Create two notifications for admin1
        n1 = client.post(
            "/api/v1/admin/notifications",
            json={"title": "Low stock alert", "body": "Tomatoes below 5 units"},
        )
        assert n1.status_code == 201
        n1_id = n1.json()["id"]

        n2 = client.post(
            "/api/v1/admin/notifications",
            json={"title": "Order escalated", "body": "Order AFFO-101 needs attention"},
        )
        assert n2.status_code == 201
        n2_id = n2.json()["id"]

        # List notifications & unread count
        lst = client.get("/api/v1/admin/notifications?is_read=false")
        assert lst.status_code == 200
        assert lst.json()["unread_count"] == 2
        assert len(lst.json()["items"]) == 2

        # Mark n1 read (idempotent)
        r1 = client.post(f"/api/v1/admin/notifications/{n1_id}/read")
        assert r1.status_code == 200
        assert r1.json()["is_read"] is True
        assert r1.json()["read_at"] is not None

        r1_again = client.post(f"/api/v1/admin/notifications/{n1_id}/read")
        assert r1_again.status_code == 200
        assert r1_again.json()["is_read"] is True

        # Cross-admin isolation: admin2 cannot mark admin1's notification read
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"identifier": admin2_phone, "password": pw},
            ).status_code
            == 200
        )
        assert client.get("/api/v1/admin/notifications").json()["unread_count"] == 0
        assert client.post(f"/api/v1/admin/notifications/{n2_id}/read").status_code == 404

        # Admin1 marks all remaining unread as read
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"identifier": admin1_phone, "password": pw},
            ).status_code
            == 200
        )
        bulk = client.post("/api/v1/admin/notifications/read-all")
        assert bulk.status_code == 200
        assert bulk.json()["marked_count"] == 1
        assert bulk.json()["unread_count"] == 0


def test_concurrent_notification_mark_read_safe(_f24_pg_engine: Engine) -> None:
    user_id = uuid.uuid4()
    notif_id = uuid.uuid4()
    with Session(_f24_pg_engine) as session:
        user = User(
            id=user_id,
            name="F24 Conc Admin",
            phone=f"+9199{user_id.int % 100_000_000:08d}",
            password_hash="$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaA",
            role="admin",
            status="active",
        )
        session.add(user)
        session.flush()
        notif = Notification(
            id=notif_id,
            user_id=user_id,
            channel="in_app",
            title="Concurrent Alert",
            body="Check stock",
            is_read=False,
        )
        session.add(notif)
        session.commit()

    try:
        worker_count = 4
        barrier = threading.Barrier(worker_count)

        def worker() -> bool:
            with Session(_f24_pg_engine) as session:
                barrier.wait(timeout=15)
                res = notifications_service.mark_notification_read(
                    session,
                    notification_id=notif_id,
                    user_id=user_id,
                )
                session.commit()
                return res.is_read

        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            results = list(executor.map(lambda _: worker(), range(worker_count)))

        assert all(results)
    finally:
        with Session(_f24_pg_engine) as session:
            session.execute(
                delete(AuditEvent).where(AuditEvent.actor_user_id == user_id)
            )
            session.execute(delete(Notification).where(Notification.id == notif_id))
            session.execute(delete(User).where(User.id == user_id))
            session.commit()
