"""Live PostgreSQL integration and concurrency tests for F13 delivery slots."""

from __future__ import annotations

import threading
import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, inspect, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.v1.endpoints.admin_delivery import router as delivery_router
from app.core.config import get_settings
from app.core.errors import ConflictError
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models.audit_event import AuditEvent
from app.models.delivery_slot import DeliverySlot
from app.models.user import User
from app.models.user_session import UserSession
from app.services import delivery as delivery_service

CSRF_HEADERS = {"Origin": "http://localhost:5173"}
IST = ZoneInfo("Asia/Kolkata")


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured.")
    engine = create_engine(test_db_url, pool_pre_ping=True, pool_size=15, max_overflow=10)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def clean_f13_db(pg_engine: Engine) -> Generator[None, None, None]:
    def _truncate() -> None:
        with Session(pg_engine) as session:
            session.execute(delete(DeliverySlot))
            session.execute(delete(AuditEvent))
            session.execute(delete(UserSession))
            session.execute(delete(User))
            session.commit()

    _truncate()
    yield
    _truncate()


def _make_client(pg_engine: Engine) -> TestClient:
    app = create_app()
    # Mount F13 router directly in test app without modifying router.py.
    app.include_router(delivery_router, prefix="/api/v1")

    def _override_db() -> Generator[Session, None, None]:
        session = Session(pg_engine)
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_db
    return TestClient(app)


def _seed_user(
    pg_engine: Engine,
    *,
    name: str,
    phone: str,
    email: str,
    role: str,
) -> uuid.UUID:
    with Session(pg_engine) as session:
        user = User(
            name=name,
            phone=phone,
            email=email,
            password_hash=hash_password("StrongPass123!"),
            role=role,
            status="active",
        )
        session.add(user)
        session.commit()
        return user.id


def _login_client(pg_engine: Engine, *, identifier: str) -> TestClient:
    client = _make_client(pg_engine)
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": identifier, "password": "StrongPass123!"},
        headers=CSRF_HEADERS,
    )
    assert resp.status_code == 200, resp.text
    return client


def test_delivery_slots_schema_migrated_and_constraints(
    pg_engine: Engine,
    clean_f13_db: None,
) -> None:
    inspector = inspect(pg_engine)
    assert "delivery_slots" in inspector.get_table_names()
    columns = {col["name"] for col in inspector.get_columns("delivery_slots")}
    assert {
        "id",
        "slot_date",
        "label",
        "start_time",
        "end_time",
        "cutoff_time",
        "capacity",
        "reserved_count",
        "is_active",
        "notes",
        "created_at",
        "updated_at",
    }.issubset(columns)

    # Verify DB-level check constraint: reserved_count <= capacity.
    with Session(pg_engine) as session:
        bad_slot = DeliverySlot(
            slot_date=date(2026, 12, 20),
            label="Bad Capacity",
            start_time=time(9, 0),
            end_time=time(12, 0),
            cutoff_time=time(8, 0),
            capacity=1,
            reserved_count=2,
            is_active=True,
        )
        session.add(bad_slot)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

    # Verify DB-level check constraint: start_time < end_time.
    with Session(pg_engine) as session:
        bad_window = DeliverySlot(
            slot_date=date(2026, 12, 20),
            label="Bad Window",
            start_time=time(12, 0),
            end_time=time(12, 0),
            cutoff_time=time(8, 0),
            capacity=5,
            reserved_count=0,
            is_active=True,
        )
        session.add(bad_window)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


def test_unconfigured_delivery_slots_returns_empty(
    pg_engine: Engine,
    clean_f13_db: None,
) -> None:
    client = _make_client(pg_engine)
    resp = client.get("/api/v1/delivery/slots")
    assert resp.status_code == 200, resp.text
    assert resp.json() == {
        "timezone": "Asia/Kolkata",
        "slots": [],
    }


def test_admin_delivery_slots_require_admin_and_audit_events(
    pg_engine: Engine,
    clean_f13_db: None,
) -> None:
    _seed_user(
        pg_engine,
        name="Customer User",
        phone="9111111111",
        email="customer-f13@example.com",
        role="customer",
    )
    admin_id = _seed_user(
        pg_engine,
        name="Admin User",
        phone="9222222222",
        email="admin-f13@example.com",
        role="admin",
    )

    anon_client = _make_client(pg_engine)
    customer_client = _login_client(pg_engine, identifier="customer-f13@example.com")
    admin_client = _login_client(pg_engine, identifier="admin-f13@example.com")

    future_date = (datetime.now(IST).date() + timedelta(days=2)).isoformat()
    create_payload = {
        "slot_date": future_date,
        "label": "Morning Fresh (9 AM - 12 PM)",
        "start_time": "09:00:00",
        "end_time": "12:00:00",
        "cutoff_time": "08:00:00",
        "capacity": 25,
        "is_active": True,
        "notes": "Standard morning route",
    }

    # Unauthenticated -> 401
    assert anon_client.get("/api/v1/admin/delivery/slots").status_code == 401
    assert (
        anon_client.post(
            "/api/v1/admin/delivery/slots",
            json=create_payload,
            headers=CSRF_HEADERS,
        ).status_code
        == 401
    )

    # Customer -> 403
    assert customer_client.get("/api/v1/admin/delivery/slots").status_code == 403
    assert (
        customer_client.post(
            "/api/v1/admin/delivery/slots",
            json=create_payload,
            headers=CSRF_HEADERS,
        ).status_code
        == 403
    )

    # Admin create -> 201
    create_resp = admin_client.post(
        "/api/v1/admin/delivery/slots",
        json=create_payload,
        headers=CSRF_HEADERS,
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()
    slot_id = created["id"]
    assert created["label"] == "Morning Fresh (9 AM - 12 PM)"
    assert created["capacity"] == 25
    assert created["reserved_count"] == 0
    assert created["remaining_capacity"] == 25

    # Public endpoint now sees the created slot
    public_resp = anon_client.get("/api/v1/delivery/slots")
    assert public_resp.status_code == 200, public_resp.text
    assert len(public_resp.json()["slots"]) == 1
    assert public_resp.json()["slots"][0]["id"] == slot_id

    # Admin list -> 200
    list_resp = admin_client.get("/api/v1/admin/delivery/slots")
    assert list_resp.status_code == 200, list_resp.text
    assert list_resp.json()["total_count"] == 1

    # Admin update -> 200
    patch_resp = admin_client.patch(
        f"/api/v1/admin/delivery/slots/{slot_id}",
        json={"capacity": 30, "is_active": False},
        headers=CSRF_HEADERS,
    )
    assert patch_resp.status_code == 200, patch_resp.text
    assert patch_resp.json()["capacity"] == 30
    assert patch_resp.json()["remaining_capacity"] == 30
    assert patch_resp.json()["is_active"] is False

    # Deactivated slot is hidden from public lookup
    public_after_deactivate = anon_client.get("/api/v1/delivery/slots")
    assert public_after_deactivate.status_code == 200
    assert public_after_deactivate.json()["slots"] == []

    # Admin delete -> 204
    delete_resp = admin_client.delete(
        f"/api/v1/admin/delivery/slots/{slot_id}",
        headers=CSRF_HEADERS,
    )
    assert delete_resp.status_code == 204, delete_resp.text

    # Verify AuditEvents
    with Session(pg_engine) as session:
        events = list(
            session.scalars(
                select(AuditEvent)
                .where(AuditEvent.entity_type == "delivery_slot")
                .order_by(AuditEvent.created_at.asc())
            ).all()
        )
        assert [e.action for e in events] == [
            "delivery.slot.created",
            "delivery.slot.updated",
            "delivery.slot.deleted",
        ]
        assert all(e.actor_user_id == admin_id for e in events)
        assert all(e.entity_id == slot_id for e in events)


def test_asia_kolkata_cutoff_enforcement(
    pg_engine: Engine,
    clean_f13_db: None,
) -> None:
    # 2026-12-15 18:45 UTC == 2026-12-16 00:15 IST (next calendar day in Asia/Kolkata!)
    now_utc_before_cutoff = datetime(2026, 12, 15, 18, 45, tzinfo=UTC)
    # 2026-12-16 02:30 UTC == 2026-12-16 08:00 IST (exact cutoff time -> closed)
    now_utc_at_cutoff = datetime(2026, 12, 16, 2, 30, tzinfo=UTC)

    ist_date = date(2026, 12, 16)
    next_ist_date = date(2026, 12, 17)

    with Session(pg_engine) as session:
        morning_slot = DeliverySlot(
            slot_date=ist_date,
            label="Morning 9-12",
            start_time=time(9, 0),
            end_time=time(12, 0),
            cutoff_time=time(8, 0),
            capacity=5,
            reserved_count=0,
            is_active=True,
        )
        full_slot = DeliverySlot(
            slot_date=ist_date,
            label="Full Slot",
            start_time=time(12, 0),
            end_time=time(15, 0),
            cutoff_time=time(11, 0),
            capacity=2,
            reserved_count=2,
            is_active=True,
        )
        tomorrow_slot = DeliverySlot(
            slot_date=next_ist_date,
            label="Tomorrow Morning",
            start_time=time(9, 0),
            end_time=time(12, 0),
            cutoff_time=time(8, 0),
            capacity=5,
            reserved_count=0,
            is_active=True,
        )
        session.add_all([morning_slot, full_slot, tomorrow_slot])
        session.commit()
        morning_id = morning_slot.id
        tomorrow_id = tomorrow_slot.id

    with Session(pg_engine) as session:
        # At 00:15 IST on 2026-12-16: morning_slot and tomorrow_slot are open; full_slot excluded.
        open_before = delivery_service.list_available_slots(
            session,
            now_utc=now_utc_before_cutoff,
        )
        assert [s.id for s in open_before.slots] == [morning_id, tomorrow_id]

        # At 08:00 IST on 2026-12-16: morning_slot cutoff passed; only tomorrow_slot remains open.
        open_at_cutoff = delivery_service.list_available_slots(
            session,
            now_utc=now_utc_at_cutoff,
        )
        assert [s.id for s in open_at_cutoff.slots] == [tomorrow_id]

        # Attempting to reserve morning_slot at cutoff raises ConflictError
        with pytest.raises(ConflictError, match="cutoff"):
            delivery_service.reserve_delivery_slot(
                session,
                slot_id=morning_id,
                now_utc=now_utc_at_cutoff,
            )
        session.rollback()

        # Reserving morning_slot before cutoff succeeds
        reserved = delivery_service.reserve_delivery_slot(
            session,
            slot_id=morning_id,
            now_utc=now_utc_before_cutoff,
            commit=True,
        )
        assert reserved.reserved_count == 1
        assert reserved.remaining_capacity == 4


def test_concurrent_for_update_slot_reservations_never_exceed_capacity(
    pg_engine: Engine,
    clean_f13_db: None,
) -> None:
    future_date = datetime.now(IST).date() + timedelta(days=3)
    with Session(pg_engine) as session:
        slot = DeliverySlot(
            slot_date=future_date,
            label="Evening Express",
            start_time=time(17, 0),
            end_time=time(20, 0),
            cutoff_time=time(16, 0),
            capacity=3,
            reserved_count=0,
            is_active=True,
        )
        session.add(slot)
        session.commit()
        slot_id = slot.id

    workers = 10
    barrier = threading.Barrier(workers)

    def _attempt_reserve() -> str:
        barrier.wait(timeout=10)
        with Session(pg_engine) as session:
            try:
                delivery_service.reserve_delivery_slot(
                    session,
                    slot_id=slot_id,
                    commit=True,
                )
                return "reserved"
            except ConflictError:
                session.rollback()
                return "full"

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda _: _attempt_reserve(), range(workers)))

    assert results.count("reserved") == 3
    assert results.count("full") == 7

    with Session(pg_engine) as session:
        persisted = session.get(DeliverySlot, slot_id)
        assert persisted is not None
        assert persisted.reserved_count == 3
        assert persisted.remaining_capacity == 0

        # Release 1 unit and verify capacity opens back up
        released = delivery_service.release_delivery_slot(
            session,
            slot_id=slot_id,
            commit=True,
        )
        assert released.reserved_count == 2
        assert released.remaining_capacity == 1
