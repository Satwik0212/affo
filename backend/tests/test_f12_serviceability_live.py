"""Live PostgreSQL integration tests for F12 configurable PIN serviceability."""

from __future__ import annotations

import uuid
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, inspect, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.api.v1.endpoints.serviceability import router as serviceability_router
from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models.audit_event import AuditEvent
from app.models.serviceability import ServiceablePincode
from app.models.user import User
from app.models.user_session import UserSession

CSRF_HEADERS = {"Origin": "http://localhost:5173"}


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured.")
    engine = create_engine(test_db_url, pool_pre_ping=True)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def clean_f12_db(pg_engine: Engine) -> Generator[None, None, None]:
    def _truncate() -> None:
        with Session(pg_engine) as session:
            session.execute(delete(ServiceablePincode))
            session.execute(delete(AuditEvent))
            session.execute(delete(UserSession))
            session.execute(delete(User))
            session.commit()

    _truncate()
    yield
    _truncate()


def _make_client(pg_engine: Engine) -> TestClient:
    app = create_app()
    # Mount F12 router directly in test app without modifying router.py.
    app.include_router(serviceability_router, prefix="/api/v1")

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


def test_serviceable_pincodes_schema_migrated(pg_engine: Engine) -> None:
    inspector = inspect(pg_engine)
    assert "serviceable_pincodes" in inspector.get_table_names()
    columns = {col["name"] for col in inspector.get_columns("serviceable_pincodes")}
    assert {
        "id",
        "pincode",
        "city",
        "state",
        "is_active",
        "min_order_minor",
        "delivery_fee_minor",
        "notes",
        "created_at",
        "updated_at",
    }.issubset(columns)


def test_unconfigured_and_invalid_pincodes_fail_closed(
    pg_engine: Engine,
    clean_f12_db: None,
) -> None:
    client = _make_client(pg_engine)

    post_resp = client.post("/api/v1/serviceability/check", json={"pincode": "560001"})
    assert post_resp.status_code == 200, post_resp.text
    assert post_resp.json() == {
        "pincode": "560001",
        "serviceable": False,
        "city": None,
        "state": None,
        "min_order_minor": None,
        "delivery_fee_minor": None,
        "notes": None,
        "available_slots": [],
    }

    get_resp = client.get("/api/v1/serviceability/check", params={"pincode": "560001"})
    assert get_resp.status_code == 200, get_resp.text
    assert get_resp.json()["serviceable"] is False

    for bad_pin in ("12345", "56000A", "5600012", "      "):
        bad_post = client.post("/api/v1/serviceability/check", json={"pincode": bad_pin})
        assert bad_post.status_code == 422, f"Expected 422 for {bad_pin!r}: {bad_post.text}"
        bad_get = client.get("/api/v1/serviceability/check", params={"pincode": bad_pin})
        assert bad_get.status_code == 422, f"Expected 422 for {bad_pin!r}: {bad_get.text}"


def test_admin_serviceability_requires_admin_role(
    pg_engine: Engine,
    clean_f12_db: None,
) -> None:
    anon = _make_client(pg_engine)
    fake_id = str(uuid.uuid4())
    assert anon.get("/api/v1/admin/serviceability/pincodes").status_code == 401
    assert (
        anon.post(
            "/api/v1/admin/serviceability/pincodes",
            json={"pincode": "560001", "city": "Bengaluru", "state": "Karnataka"},
            headers=CSRF_HEADERS,
        ).status_code
        == 401
    )
    assert (
        anon.patch(
            f"/api/v1/admin/serviceability/pincodes/{fake_id}",
            json={"is_active": False},
            headers=CSRF_HEADERS,
        ).status_code
        == 401
    )
    assert (
        anon.delete(
            f"/api/v1/admin/serviceability/pincodes/{fake_id}",
            headers=CSRF_HEADERS,
        ).status_code
        == 401
    )

    _seed_user(
        pg_engine,
        name="Customer User",
        phone="+919800000001",
        email="customer-f12@annapurna.test",
        role="customer",
    )
    customer_client = _login_client(pg_engine, identifier="customer-f12@annapurna.test")
    assert customer_client.get("/api/v1/admin/serviceability/pincodes").status_code == 403
    assert (
        customer_client.post(
            "/api/v1/admin/serviceability/pincodes",
            json={"pincode": "560001", "city": "Bengaluru", "state": "Karnataka"},
            headers=CSRF_HEADERS,
        ).status_code
        == 403
    )


def test_admin_crud_audit_events_and_public_serviceability_lifecycle(
    pg_engine: Engine,
    clean_f12_db: None,
) -> None:
    admin_id = _seed_user(
        pg_engine,
        name="Admin User",
        phone="+919800000002",
        email="admin-f12@annapurna.test",
        role="admin",
    )
    admin = _login_client(pg_engine, identifier="admin-f12@annapurna.test")
    public = _make_client(pg_engine)

    # 1. Create active PIN code
    create_resp = admin.post(
        "/api/v1/admin/serviceability/pincodes",
        json={
            "pincode": " 560001 ",
            "city": "Bengaluru",
            "state": "Karnataka",
            "is_active": True,
            "min_order_minor": 29900,
            "delivery_fee_minor": 3000,
            "notes": "Central zone",
        },
        headers=CSRF_HEADERS,
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()
    pincode_id = created["id"]
    assert created["pincode"] == "560001"
    assert created["city"] == "Bengaluru"
    assert created["state"] == "Karnataka"
    assert created["is_active"] is True
    assert created["min_order_minor"] == 29900
    assert created["delivery_fee_minor"] == 3000
    assert created["notes"] == "Central zone"

    # Duplicate PIN returns 409
    dup_resp = admin.post(
        "/api/v1/admin/serviceability/pincodes",
        json={"pincode": "560001", "city": "Bengaluru", "state": "Karnataka"},
        headers=CSRF_HEADERS,
    )
    assert dup_resp.status_code == 409, dup_resp.text

    # 2. Public check now returns serviceable=True
    check_post = public.post("/api/v1/serviceability/check", json={"pincode": "560001"})
    assert check_post.status_code == 200, check_post.text
    assert check_post.json() == {
        "pincode": "560001",
        "serviceable": True,
        "city": "Bengaluru",
        "state": "Karnataka",
        "min_order_minor": 29900,
        "delivery_fee_minor": 3000,
        "notes": "Central zone",
        "available_slots": [],
    }
    check_get = public.get("/api/v1/serviceability/check", params={"pincode": "560001"})
    assert check_get.status_code == 200
    assert check_get.json()["serviceable"] is True

    # 3. Admin list & filter
    list_resp = admin.get(
        "/api/v1/admin/serviceability/pincodes",
        params={"query": "Bengaluru", "is_active": True},
    )
    assert list_resp.status_code == 200, list_resp.text
    assert list_resp.json()["total_count"] == 1
    assert list_resp.json()["items"][0]["id"] == pincode_id

    # 4. Admin update & deactivate
    patch_resp = admin.patch(
        f"/api/v1/admin/serviceability/pincodes/{pincode_id}",
        json={"is_active": False, "delivery_fee_minor": 4500, "notes": None},
        headers=CSRF_HEADERS,
    )
    assert patch_resp.status_code == 200, patch_resp.text
    patched = patch_resp.json()
    assert patched["is_active"] is False
    assert patched["delivery_fee_minor"] == 4500
    assert patched["notes"] is None

    # Deactivated PIN fails closed
    check_inactive = public.post("/api/v1/serviceability/check", json={"pincode": "560001"})
    assert check_inactive.status_code == 200
    assert check_inactive.json()["serviceable"] is False

    # 5. Admin delete
    del_resp = admin.delete(
        f"/api/v1/admin/serviceability/pincodes/{pincode_id}",
        headers=CSRF_HEADERS,
    )
    assert del_resp.status_code == 204, del_resp.text

    assert (
        admin.patch(
            f"/api/v1/admin/serviceability/pincodes/{pincode_id}",
            json={"is_active": True},
            headers=CSRF_HEADERS,
        ).status_code
        == 404
    )
    assert (
        admin.delete(
            f"/api/v1/admin/serviceability/pincodes/{pincode_id}",
            headers=CSRF_HEADERS,
        ).status_code
        == 404
    )

    # 6. Verify AuditEvent trail in PostgreSQL
    with Session(pg_engine) as session:
        events = list(
            session.scalars(
                select(AuditEvent)
                .where(AuditEvent.entity_type == "serviceable_pincode")
                .order_by(AuditEvent.created_at.asc())
            ).all()
        )
        assert [e.action for e in events] == [
            "serviceability.pincode.created",
            "serviceability.pincode.updated",
            "serviceability.pincode.deleted",
        ]
        assert all(e.actor_user_id == admin_id for e in events)
        assert all(e.entity_id == pincode_id for e in events)


def test_serviceability_admin_search_escapes_like_wildcards(
    pg_engine: Engine,
    clean_f12_db: None,
) -> None:
    _seed_user(
        pg_engine,
        name="Admin Wildcard",
        phone="+919888877771",
        email="admin_wildcard@example.com",
        role="admin",
    )
    with _login_client(pg_engine, identifier="+919888877771") as admin:
        create_resp = admin.post(
            "/api/v1/admin/serviceability/pincodes",
            json={
                "pincode": "560099",
                "city": "Bengaluru",
                "state": "Karnataka",
                "is_active": True,
                "min_order_minor": 0,
                "delivery_fee_minor": 0,
            },
            headers=CSRF_HEADERS,
        )
        assert create_resp.status_code == 201, create_resp.text

        pct = admin.get("/api/v1/admin/serviceability/pincodes", params={"query": "%"})
        assert pct.status_code == 200
        assert pct.json()["items"] == []

        underscore = admin.get("/api/v1/admin/serviceability/pincodes", params={"query": "_"})
        assert underscore.status_code == 200
        assert underscore.json()["items"] == []
