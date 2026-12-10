"""Live PostgreSQL integration and concurrency tests for F07 customer auth hardening."""

from __future__ import annotations

import threading
import uuid
from collections import Counter
from collections.abc import Generator, Iterator
from concurrent.futures import ThreadPoolExecutor

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.db.session import get_db
from app.main import create_app
from app.models import User, UserSession
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def _f07_pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured; skipping live PostgreSQL F07 tests.")

    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url, pool_size=10, max_overflow=10)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def _f07_db_session(_f07_pg_engine: Engine) -> Generator[Session, None, None]:
    with _f07_pg_engine.connect() as connection:
        outer_tx = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer_tx.rollback()


def test_live_phone_normalization_duplicate_active_check_and_logout(
    _f07_db_session: Session,
) -> None:
    rate_limiter.clear()
    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield _f07_db_session

    app.dependency_overrides[get_db] = override_get_db

    raw_suffix = f"{uuid.uuid4().int % 100_000_000:08d}"
    ten_digit = f"98{raw_suffix}"
    formatted_phone = f"+91 {ten_digit[:5]}-{ten_digit[5:]}"
    email = f"f07-{uuid.uuid4().hex[:8]}@example.com"

    try:
        with TestClient(app) as client:
            # 1. Register with formatted phone -> stored as canonical +91XXXXXXXXXX
            reg = client.post(
                "/api/v1/auth/register",
                json={
                    "name": "F07 Customer",
                    "phone": formatted_phone,
                    "email": email,
                    "password": "StrongPassword123",
                },
                headers={"X-Forwarded-For": "198.51.100.10"},
            )
            assert reg.status_code == 201
            body = reg.json()
            assert body["phone"] == f"+91{ten_digit}"
            assert "password_hash" not in body
            assert "HttpOnly" in reg.headers.get("set-cookie", "")

            # 2. Duplicate registration with unformatted 10-digit / 0-prefixed variant -> 409
            dup1 = client.post(
                "/api/v1/auth/register",
                json={
                    "name": "Dup",
                    "phone": ten_digit,
                    "password": "StrongPassword123",
                },
                headers={"X-Forwarded-For": "198.51.100.11"},
            )
            assert dup1.status_code == 409
            assert dup1.json()["error"]["code"] == "conflict"

            dup2 = client.post(
                "/api/v1/auth/register",
                json={
                    "name": "Dup",
                    "phone": f"0{ten_digit}",
                    "password": "StrongPassword123",
                },
                headers={"X-Forwarded-For": "198.51.100.12"},
            )
            assert dup2.status_code == 409

            # 3. Login with 10-digit variant works and /me succeeds
            login = client.post(
                "/api/v1/auth/login",
                json={"identifier": ten_digit, "password": "StrongPassword123"},
                headers={"X-Forwarded-For": "198.51.100.13"},
            )
            assert login.status_code == 200
            assert login.json()["id"] == body["id"]

            me = client.get("/api/v1/me")
            assert me.status_code == 200

            # 4. Logout revokes session and /me returns 401
            logout = client.post(
                "/api/v1/auth/logout",
                headers={"Origin": "http://localhost:5173"},
            )
            assert logout.status_code == 204
            assert client.get("/api/v1/me").status_code == 401

            # 5. Suspended/inactive users are rejected on login (401)
            user_row = _f07_db_session.scalar(select(User).where(User.id == uuid.UUID(body["id"])))
            assert user_row is not None
            user_row.status = "suspended"
            _f07_db_session.flush()

            susp_login = client.post(
                "/api/v1/auth/login",
                json={"identifier": email, "password": "StrongPassword123"},
                headers={"X-Forwarded-For": "198.51.100.14"},
            )
            assert susp_login.status_code == 401
            assert susp_login.json()["error"]["code"] == "invalid_credentials"
    finally:
        rate_limiter.clear()


def test_live_concurrent_duplicate_registration_returns_409_never_500(
    _f07_pg_engine: Engine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "testclient")
    get_settings.cache_clear()
    rate_limiter.clear()
    raw_suffix = f"{uuid.uuid4().int % 100_000_000:08d}"
    phone = f"97{raw_suffix}"
    canonical_phone = f"+91{phone}"
    worker_count = 6
    barrier = threading.Barrier(worker_count)

    def register_worker(idx: int) -> int:
        app = create_app()

        def override_get_db() -> Iterator[Session]:
            with Session(_f07_pg_engine) as session:
                yield session

        app.dependency_overrides[get_db] = override_get_db
        with TestClient(app, raise_server_exceptions=False) as client:
            barrier.wait(timeout=15)
            res = client.post(
                "/api/v1/auth/register",
                json={
                    "name": f"Conc User {idx}",
                    "phone": phone,
                    "password": "StrongPassword123",
                },
                headers={"X-Forwarded-For": f"198.51.101.{idx + 1}"},
            )
            return res.status_code

    try:
        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            statuses = list(executor.map(register_worker, range(worker_count)))

        counts = Counter(statuses)
        assert counts[201] == 1
        assert counts[409] == worker_count - 1
        assert counts.get(500, 0) == 0
    finally:
        rate_limiter.clear()
        monkeypatch.delenv("TRUSTED_PROXY_IPS", raising=False)
        get_settings.cache_clear()
        with Session(_f07_pg_engine) as session:
            user = session.scalar(select(User).where(User.phone == canonical_phone))
            if user is not None:
                session.execute(delete(UserSession).where(UserSession.user_id == user.id))
                session.execute(delete(User).where(User.id == user.id))
                session.commit()


def test_live_register_and_login_rate_limiting(_f07_db_session: Session) -> None:
    rate_limiter.clear()
    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield _f07_db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            for i in range(5):
                res = client.post(
                    "/api/v1/auth/register",
                    json={
                        "name": f"RL {i}",
                        "phone": f"96{uuid.uuid4().int % 100_000_000:08d}",
                        "password": "StrongPassword123",
                    },
                    headers={"X-Forwarded-For": "203.0.113.55"},
                )
                assert res.status_code == 201

            limited = client.post(
                "/api/v1/auth/register",
                json={
                    "name": "RL Over",
                    "phone": f"96{uuid.uuid4().int % 100_000_000:08d}",
                    "password": "StrongPassword123",
                },
                headers={"X-Forwarded-For": "203.0.113.55"},
            )
            assert limited.status_code == 429
            assert limited.json()["error"]["code"] == "rate_limit_exceeded"
    finally:
        rate_limiter.clear()
