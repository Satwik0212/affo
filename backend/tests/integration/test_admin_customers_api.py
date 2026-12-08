"""Live PostgreSQL integration tests for F22 customer administration."""

from __future__ import annotations

import uuid
from collections.abc import Generator, Iterator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password, hash_session_token
from app.db.session import get_db
from app.main import create_app
from app.models import AuditEvent, DeletionRequest, User, UserSession
from scripts.create_owner import ensure_owner_user
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def _f22_pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping live PostgreSQL F22 customer tests."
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
def _f22_db_session(_f22_pg_engine: Engine) -> Generator[Session, None, None]:
    with _f22_pg_engine.connect() as connection:
        outer_tx = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer_tx.rollback()


def _seed_customer(
    session: Session,
    *,
    name: str,
    phone: str,
    email: str | None = None,
    status: str = "active",
    created_at: datetime | None = None,
) -> User:
    user = User(
        name=name,
        phone=phone,
        email=email,
        password_hash=hash_password("CustomerSecret123"),
        role="customer",
        status=status,
        created_at=created_at or datetime.now(UTC),
    )
    session.add(user)
    session.flush()
    return user


def test_live_customer_admin_rbac_pagination_search_detail_and_redaction(
    _f22_db_session: Session,
) -> None:
    owner_phone = f"+9199{uuid.uuid4().int % 100_000_000:08d}"
    owner_password = f"OwnerPass-{uuid.uuid4().hex[:8]}"
    owner, _ = ensure_owner_user(
        _f22_db_session,
        name="F22 Owner",
        phone=owner_phone,
        email=f"f22-owner-{uuid.uuid4().hex[:6]}@example.com",
        password=owner_password,
    )

    t0 = datetime(2026, 12, 8, 10, 0, 0, tzinfo=UTC)
    c1 = _seed_customer(
        _f22_db_session,
        name="Asha Rao",
        phone="+919811110001",
        email="asha.f22@example.com",
        created_at=t0,
    )
    c2 = _seed_customer(
        _f22_db_session,
        name="Vikram Patel",
        phone="+919811110002",
        email="vikram.f22@example.com",
        created_at=t0 + timedelta(minutes=1),
    )
    c3 = _seed_customer(
        _f22_db_session,
        name="Meera Nair",
        phone="+919811110003",
        email="meera.f22@example.com",
        created_at=t0 + timedelta(minutes=2),
    )

    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield _f22_db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        # Unauthenticated -> 401
        assert client.get("/api/v1/admin/customers").status_code == 401
        assert client.get(f"/api/v1/admin/customers/{c1.id}").status_code == 401
        assert (
            client.patch(
                f"/api/v1/admin/customers/{c1.id}/status",
                json={"status": "suspended", "reason": "Hold"},
            ).status_code
            == 401
        )

        # Customer -> 403
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"identifier": c1.phone, "password": "CustomerSecret123"},
            ).status_code
            == 200
        )
        assert client.get("/api/v1/admin/customers").status_code == 403
        assert client.get(f"/api/v1/admin/customers/{c1.id}").status_code == 403

        # Admin login
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"identifier": owner_phone, "password": owner_password},
            ).status_code
            == 200
        )

        # Bounded limit validation -> 422
        assert client.get("/api/v1/admin/customers?limit=0").status_code == 422
        assert client.get("/api/v1/admin/customers?limit=101").status_code == 422
        assert client.get("/api/v1/admin/customers?cursor=bad-cursor").status_code == 422

        # Keyset cursor pagination & deterministic newest-first order
        p1 = client.get("/api/v1/admin/customers?limit=2")
        assert p1.status_code == 200
        d1 = p1.json()
        assert len(d1["items"]) == 2
        assert d1["has_more"] is True
        assert d1["items"][0]["id"] == str(c3.id)
        assert d1["items"][1]["id"] == str(c2.id)

        p2 = client.get(f"/api/v1/admin/customers?limit=2&cursor={d1['next_cursor']}")
        assert p2.status_code == 200
        d2 = p2.json()
        assert [item["id"] for item in d2["items"]] == [str(c1.id)]
        assert d2["has_more"] is False

        # Search by normalized name/phone/email
        search_res = client.get("/api/v1/admin/customers?query=  vikram.f22  ")
        assert search_res.status_code == 200
        assert [i["id"] for i in search_res.json()["items"]] == [str(c2.id)]

        # Detail retrieval & secret/PII redaction
        det_res = client.get(f"/api/v1/admin/customers/{c1.id}")
        assert det_res.status_code == 200
        det = det_res.json()
        assert det["id"] == str(c1.id)
        assert "password_hash" not in det
        assert "sessions" not in det
        assert det["order_count"] == 0
        assert det["deletion_requests"] == []

        # Missing customer or admin user ID -> 404
        assert client.get(f"/api/v1/admin/customers/{uuid.uuid4()}").status_code == 404
        assert client.get(f"/api/v1/admin/customers/{owner.id}").status_code == 404
        assert client.get("/api/v1/admin/customers/not-a-uuid").status_code == 422


def test_live_customer_status_transitions_concurrency_and_deletion_requests(
    _f22_db_session: Session,
) -> None:
    owner_phone = f"+9199{uuid.uuid4().int % 100_000_000:08d}"
    owner_password = f"OwnerPass-{uuid.uuid4().hex[:8]}"
    ensure_owner_user(
        _f22_db_session,
        name="F22 Owner 2",
        phone=owner_phone,
        email=f"f22-owner2-{uuid.uuid4().hex[:6]}@example.com",
        password=owner_password,
    )

    cust = _seed_customer(
        _f22_db_session,
        name="Rohan Verma",
        phone="+919822220001",
        email="rohan.f22@example.com",
    )
    active_sess = UserSession(
        user_id=cust.id,
        token_hash=hash_session_token("rohan-live-token"),
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    _f22_db_session.add(active_sess)

    pending_cust = _seed_customer(
        _f22_db_session,
        name="Priya Nair",
        phone="+919822220002",
        status="pending_deletion",
    )
    del_req = DeletionRequest(user_id=pending_cust.id, status="pending")
    _f22_db_session.add(del_req)
    _f22_db_session.flush()

    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield _f22_db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"identifier": owner_phone, "password": owner_password},
            ).status_code
            == 200
        )

        # Suspend customer -> revokes active session and records AuditEvent
        susp_res = client.patch(
            f"/api/v1/admin/customers/{cust.id}/status",
            json={
                "status": "suspended",
                "reason": "Fraud review",
                "expected_updated_at": cust.updated_at.isoformat(),
            },
        )
        assert susp_res.status_code == 200
        assert susp_res.json()["status"] == "suspended"

        _f22_db_session.refresh(active_sess)
        assert active_sess.revoked_at is not None

        # Stale expected_updated_at -> 409 Conflict
        stale_res = client.patch(
            f"/api/v1/admin/customers/{cust.id}/status",
            json={
                "status": "active",
                "reason": "Reactivate",
                "expected_updated_at": (cust.updated_at - timedelta(minutes=5)).isoformat(),
            },
        )
        assert stale_res.status_code == 409

        # Same status -> 409 Conflict
        dup_res = client.patch(
            f"/api/v1/admin/customers/{cust.id}/status",
            json={"status": "suspended", "reason": "Duplicate"},
        )
        assert dup_res.status_code == 409

        # Reactivate customer -> 200
        react_res = client.patch(
            f"/api/v1/admin/customers/{cust.id}/status",
            json={"status": "active", "reason": "Cleared review"},
        )
        assert react_res.status_code == 200
        assert react_res.json()["status"] == "active"

        # Invalid transition from pending_deletion -> suspended -> 409
        inv_res = client.patch(
            f"/api/v1/admin/customers/{pending_cust.id}/status",
            json={"status": "suspended", "reason": "Invalid"},
        )
        assert inv_res.status_code == 409

        # Deletion request visibility + reject restores customer to active
        det_pending = client.get(f"/api/v1/admin/customers/{pending_cust.id}")
        assert det_pending.status_code == 200
        assert det_pending.json()["deletion_requests"][0]["status"] == "pending"

        rej_res = client.post(
            f"/api/v1/admin/customers/{pending_cust.id}/deletion-requests/{del_req.id}/resolve",
            json={"action": "reject", "reason": "Customer requested cancellation"},
        )
        assert rej_res.status_code == 200
        assert rej_res.json()["status"] == "active"
        assert rej_res.json()["deletion_requests"][0]["status"] == "rejected"

        # Re-resolving already resolved deletion request -> 409
        again_res = client.post(
            f"/api/v1/admin/customers/{pending_cust.id}/deletion-requests/{del_req.id}/resolve",
            json={"action": "approve"},
        )
        assert again_res.status_code == 409

        # Verify AuditEvents recorded
        audits = _f22_db_session.scalars(
            select(AuditEvent).where(
                AuditEvent.action.in_(
                    ("customer.status_updated", "customer.deletion_request_rejected")
                )
            )
        ).all()
        assert len(audits) >= 3
