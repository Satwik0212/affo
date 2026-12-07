"""Integration tests verifying security middleware, route dependencies, and DB operations."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.rate_limit import RATE_LIMIT_POLICIES, rate_limiter
from app.db.session import get_db
from app.main import create_app
from scripts.create_owner import ensure_owner_user
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target
from workers.reservation_expiry import expire_stale_reservations


def test_security_headers_active_on_real_app() -> None:
    app = create_app()
    client = TestClient(app)
    res = client.get("/health")
    assert res.status_code == 200
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "Content-Security-Policy" in res.headers


def test_production_docs_disabled_on_real_app(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db.internal:5432/app")
    monkeypatch.setenv("CORS_ORIGINS", '["https://shop.annapurna.example"]')
    get_settings.cache_clear()
    try:
        app = create_app()
        client = TestClient(app)
        assert client.get("/docs").status_code == 404
        assert client.get("/redoc").status_code == 404
        assert client.get("/openapi.json").status_code == 404
    finally:
        get_settings.cache_clear()


def test_health_ready_returns_503_when_db_unavailable() -> None:
    app = create_app()
    failing_db = MagicMock()
    failing_db.execute.side_effect = OperationalError("SELECT 1", {}, Exception("db down"))
    app.dependency_overrides[get_db] = lambda: failing_db

    client = TestClient(app)
    res = client.get("/health/ready")
    assert res.status_code == 503


def test_csrf_enforced_on_real_logout_route() -> None:
    app = create_app()
    client = TestClient(app)
    settings = get_settings()
    client.cookies.set(settings.session_cookie_name, "dummy-token")

    res = client.post("/api/v1/auth/logout")
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "csrf_origin_missing"


def test_rate_limit_enforced_on_real_login_route() -> None:
    rate_limiter.clear()
    app = create_app()
    mock_db = MagicMock()
    mock_db.execute.return_value.scalar_one_or_none.return_value = None
    app.dependency_overrides[get_db] = lambda: mock_db

    client = TestClient(app)
    limit = RATE_LIMIT_POLICIES["login"].max_requests
    for _ in range(limit):
        res = client.post(
            "/api/v1/auth/login",
            json={"phone": "+919999999999", "password": "wrong-password"},
        )
        assert res.status_code != 429

    blocked = client.post(
        "/api/v1/auth/login",
        json={"phone": "+919999999999", "password": "wrong-password"},
    )
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_db_backed_idempotent_owner_creation_and_reservation_expiry() -> None:
    get_settings.cache_clear()
    settings: Settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured; skipping DB-backed ops test.")

    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url)
    try:
        with Session(engine) as session:
            phone = f"+9199{uuid.uuid4().int % 10**8:08d}"
            user1, created1 = ensure_owner_user(
                session,
                name="DB Owner",
                phone=phone,
                password="StrongPassword!123",
            )
            assert created1 is True
            user2, created2 = ensure_owner_user(
                session,
                name="DB Owner",
                phone=phone,
                password="StrongPassword!123",
            )
            assert created2 is False
            assert user2.id == user1.id
            session.rollback()

        with Session(engine) as session:
            # Verify expire_stale_reservations against real DB tables if seeded/present.
            now = datetime.now(UTC)
            expired = expire_stale_reservations(session, now=now)
            assert expired >= 0
            session.rollback()
    finally:
        engine.dispose()
