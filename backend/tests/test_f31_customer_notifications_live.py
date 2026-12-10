"""Live PostgreSQL integration tests for F31 customer website notifications."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, delete, select
from sqlalchemy.orm import Session

from app.api.v1.endpoints import notifications as notifications_endpoint
from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models.notification import Notification
from app.models.user import User
from app.models.user_session import UserSession
from app.services import notifications as notifications_service
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target

CSRF_HEADERS = {"Origin": "http://localhost:5173"}


@pytest.fixture(scope="module")
def f31_pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured; skipping live F31 tests.")

    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url, pool_size=8, max_overflow=8, pool_pre_ping=True)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def clean_f31_db(f31_pg_engine: Engine) -> Generator[None, None, None]:
    def _cleanup() -> None:
        with Session(f31_pg_engine) as session:
            session.execute(delete(Notification))
            session.execute(delete(UserSession))
            session.execute(delete(User))
            session.commit()

    _cleanup()
    yield
    _cleanup()


def _make_client(
    pg_engine: Engine,
    cookies: dict[str, str] | None = None,
) -> TestClient:
    app = create_app()
    # Mount customer notifications router in tests until router.py wiring is applied on merge.
    existing_paths = {getattr(route, "path", None) for route in app.routes}
    if "/api/v1/me/notifications" not in existing_paths:
        app.include_router(notifications_endpoint.router, prefix="/api/v1")

    def _override_db() -> Generator[Session, None, None]:
        session = Session(pg_engine)
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_db
    return TestClient(app, cookies=cookies)


def _create_customer_and_login(
    pg_engine: Engine,
    *,
    name: str,
    phone_suffix: str,
) -> tuple[User, dict[str, str]]:
    password = f"CustPass-{uuid.uuid4().hex[:8]}"
    phone = f"+9197{phone_suffix}"
    with Session(pg_engine) as session:
        user = User(
            name=name,
            phone=phone,
            email=f"{name.lower().replace(' ', '-')}-{uuid.uuid4().hex[:6]}@example.com",
            password_hash=hash_password(password),
            role="customer",
            status="active",
        )
        session.add(user)
        session.commit()
        session.refresh(user)

    with _make_client(pg_engine) as client:
        resp = client.post(
            "/api/v1/auth/login",
            json={"identifier": phone, "password": password},
            headers=CSRF_HEADERS,
        )
        assert resp.status_code == 200, resp.text
        cookie_name = get_settings().session_cookie_name
        return user, {cookie_name: resp.cookies[cookie_name]}


def _insert_notification(
    pg_engine: Engine,
    *,
    user_id: uuid.UUID,
    title: str,
    body: str = "Notification body",
    channel: str = "in_app",
    is_read: bool = False,
    read_at: datetime | None = None,
    created_at: datetime | None = None,
) -> Notification:
    with Session(pg_engine) as session:
        notif = Notification(
            user_id=user_id,
            channel=channel,
            title=title,
            body=body,
            is_read=is_read,
            read_at=read_at,
            created_at=created_at if created_at is not None else datetime.now(UTC),
        )
        session.add(notif)
        session.commit()
        session.refresh(notif)
        return notif


def test_f31_unauthenticated_requests_return_401(
    f31_pg_engine: Engine,
    clean_f31_db: None,
) -> None:
    with _make_client(f31_pg_engine) as anon:
        list_resp = anon.get("/api/v1/me/notifications")
        assert list_resp.status_code == 401

        read_resp = anon.post(
            f"/api/v1/me/notifications/{uuid.uuid4()}/read",
            headers=CSRF_HEADERS,
        )
        assert read_resp.status_code == 401

        read_all_resp = anon.post(
            "/api/v1/me/notifications/read-all",
            headers=CSRF_HEADERS,
        )
        assert read_all_resp.status_code == 401


def test_f31_ownership_isolation_and_not_found(
    f31_pg_engine: Engine,
    clean_f31_db: None,
) -> None:
    cust_a, cookies_a = _create_customer_and_login(
        f31_pg_engine, name="Customer A", phone_suffix="10000001"
    )
    cust_b, cookies_b = _create_customer_and_login(
        f31_pg_engine, name="Customer B", phone_suffix="10000002"
    )

    notif_a = _insert_notification(f31_pg_engine, user_id=cust_a.id, title="Order A Confirmed")
    notif_b = _insert_notification(f31_pg_engine, user_id=cust_b.id, title="Order B Confirmed")

    with _make_client(f31_pg_engine, cookies=cookies_a) as client_a:
        list_resp = client_a.get("/api/v1/me/notifications")
        assert list_resp.status_code == 200
        body = list_resp.json()
        assert body["unread_count"] == 1
        assert [item["id"] for item in body["items"]] == [str(notif_a.id)]

        # Customer A cannot mark Customer B's notification as read -> 404
        cross_read = client_a.post(
            f"/api/v1/me/notifications/{notif_b.id}/read",
            headers=CSRF_HEADERS,
        )
        assert cross_read.status_code == 404

        # Non-existent UUID -> 404
        missing_read = client_a.post(
            f"/api/v1/me/notifications/{uuid.uuid4()}/read",
            headers=CSRF_HEADERS,
        )
        assert missing_read.status_code == 404

        # Invalid UUID -> 422
        invalid_read = client_a.post(
            "/api/v1/me/notifications/not-a-uuid/read",
            headers=CSRF_HEADERS,
        )
        assert invalid_read.status_code == 422

    # Verify Customer B's notification is untouched
    with _make_client(f31_pg_engine, cookies=cookies_b) as client_b:
        b_list = client_b.get("/api/v1/me/notifications")
        assert b_list.status_code == 200
        b_items = b_list.json()["items"]
        assert len(b_items) == 1
        assert b_items[0]["id"] == str(notif_b.id)
        assert b_items[0]["is_read"] is False


def test_f31_is_read_filter_and_keyset_pagination(
    f31_pg_engine: Engine,
    clean_f31_db: None,
) -> None:
    cust, cookies = _create_customer_and_login(
        f31_pg_engine, name="Paginated Customer", phone_suffix="10000003"
    )
    base_time = datetime.now(UTC) - timedelta(hours=5)
    # Create 4 unread and 1 read notifications with distinct timestamps
    created_ids: list[str] = []
    for idx in range(4):
        n = _insert_notification(
            f31_pg_engine,
            user_id=cust.id,
            title=f"Unread {idx}",
            is_read=False,
            created_at=base_time + timedelta(minutes=idx * 10),
        )
        created_ids.append(str(n.id))

    read_notif = _insert_notification(
        f31_pg_engine,
        user_id=cust.id,
        title="Already Read",
        is_read=True,
        read_at=base_time + timedelta(minutes=50),
        created_at=base_time + timedelta(minutes=45),
    )

    with _make_client(f31_pg_engine, cookies=cookies) as client:
        # Filter unread only, paginate with limit=2
        p1 = client.get("/api/v1/me/notifications", params={"is_read": "false", "limit": 2})
        assert p1.status_code == 200
        d1 = p1.json()
        assert d1["unread_count"] == 4
        assert d1["has_more"] is True
        assert d1["next_cursor"] is not None
        assert len(d1["items"]) == 2

        p2 = client.get(
            "/api/v1/me/notifications",
            params={"is_read": "false", "limit": 2, "cursor": d1["next_cursor"]},
        )
        assert p2.status_code == 200
        d2 = p2.json()
        assert d2["has_more"] is False
        assert d2["next_cursor"] is None
        assert len(d2["items"]) == 2

        seen_unread = [item["id"] for item in d1["items"] + d2["items"]]
        assert seen_unread == list(reversed(created_ids))

        # Filter read only
        read_resp = client.get("/api/v1/me/notifications", params={"is_read": "true"})
        assert read_resp.status_code == 200
        read_data = read_resp.json()
        assert read_data["unread_count"] == 4
        assert [item["id"] for item in read_data["items"]] == [str(read_notif.id)]

        # Malformed cursor -> 422
        bad_cursor = client.get("/api/v1/me/notifications", params={"cursor": "bad-cursor"})
        assert bad_cursor.status_code == 422


def test_f31_idempotent_mark_read_concurrent_and_read_all(
    f31_pg_engine: Engine,
    clean_f31_db: None,
) -> None:
    cust, cookies = _create_customer_and_login(
        f31_pg_engine, name="Idempotent Customer", phone_suffix="10000004"
    )
    other, _ = _create_customer_and_login(
        f31_pg_engine, name="Other Customer", phone_suffix="10000005"
    )
    n1 = _insert_notification(f31_pg_engine, user_id=cust.id, title="Shipped")
    n2 = _insert_notification(f31_pg_engine, user_id=cust.id, title="Delivered")
    other_n = _insert_notification(f31_pg_engine, user_id=other.id, title="Other Unread")

    with _make_client(f31_pg_engine, cookies=cookies) as client:
        first_read = client.post(
            f"/api/v1/me/notifications/{n1.id}/read",
            headers=CSRF_HEADERS,
        )
        assert first_read.status_code == 200
        first_data = first_read.json()
        assert first_data["is_read"] is True
        assert first_data["read_at"] is not None

        # Second call is idempotent and preserves read_at
        second_read = client.post(
            f"/api/v1/me/notifications/{n1.id}/read",
            headers=CSRF_HEADERS,
        )
        assert second_read.status_code == 200
        second_data = second_read.json()
        assert second_data["is_read"] is True
        assert datetime.fromisoformat(second_data["read_at"]) == datetime.fromisoformat(
            first_data["read_at"]
        )

    # Concurrent mark-read on n2 both succeed cleanly
    def _call_read() -> int:
        with _make_client(f31_pg_engine, cookies=cookies) as c:
            r = c.post(f"/api/v1/me/notifications/{n2.id}/read", headers=CSRF_HEADERS)
            return r.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(lambda _: _call_read(), range(2)))
    assert statuses == [200, 200]

    # Add one more unread and test read-all
    n3 = _insert_notification(f31_pg_engine, user_id=cust.id, title="Review Reminder")
    with _make_client(f31_pg_engine, cookies=cookies) as client:
        bulk_resp = client.post("/api/v1/me/notifications/read-all", headers=CSRF_HEADERS)
        assert bulk_resp.status_code == 200
        assert bulk_resp.json() == {"marked_count": 1, "unread_count": 0}

        list_after = client.get("/api/v1/me/notifications")
        assert list_after.status_code == 200
        assert list_after.json()["unread_count"] == 0
        assert all(item["is_read"] for item in list_after.json()["items"])
        assert str(n3.id) in {item["id"] for item in list_after.json()["items"]}

    with Session(f31_pg_engine) as session:
        other_row = session.scalar(select(Notification).where(Notification.id == other_n.id))
        assert other_row is not None
        assert other_row.is_read is False


def test_f31_90_day_retention_window_and_purge_helper(
    f31_pg_engine: Engine,
    clean_f31_db: None,
) -> None:
    cust, cookies = _create_customer_and_login(
        f31_pg_engine, name="Retention Customer", phone_suffix="10000006"
    )
    now = datetime.now(UTC)
    expired = _insert_notification(
        f31_pg_engine,
        user_id=cust.id,
        title="Expired 91 days ago",
        is_read=False,
        created_at=now - timedelta(days=91),
    )
    active = _insert_notification(
        f31_pg_engine,
        user_id=cust.id,
        title="Active 89 days ago",
        is_read=False,
        created_at=now - timedelta(days=89),
    )

    with _make_client(f31_pg_engine, cookies=cookies) as client:
        resp = client.get("/api/v1/me/notifications")
        assert resp.status_code == 200
        data = resp.json()
        assert data["unread_count"] == 1
        assert [item["id"] for item in data["items"]] == [str(active.id)]

    with Session(f31_pg_engine) as session:
        purged = notifications_service.purge_expired_notifications(session, now=now)
        session.commit()
        assert purged == 1
        assert session.get(Notification, expired.id) is None
        assert session.get(Notification, active.id) is not None
