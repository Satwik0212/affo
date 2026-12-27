"""Integration tests for admin-only ImageKit upload authorization."""

from __future__ import annotations

import hashlib
import hmac
import time
from collections.abc import Generator

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limiter
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models.user import User
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target

CSRF_HEADERS = {"Origin": "http://localhost:5173"}


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured.")
    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")
    engine = create_engine(test_db_url, pool_pre_ping=True)
    try:
        yield engine
    finally:
        engine.dispose()


def _truncate_tables(engine: Engine) -> None:
    with Session(engine) as session:
        session.execute(
            text("TRUNCATE TABLE user_sessions, users RESTART IDENTITY CASCADE")
        )
        session.commit()


@pytest.fixture()
def clean_db(pg_engine: Engine) -> Generator[Engine, None, None]:
    rate_limiter.clear()
    _truncate_tables(pg_engine)
    try:
        yield pg_engine
    finally:
        _truncate_tables(pg_engine)


def _make_client(engine: Engine) -> TestClient:
    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app)


def _seed_user_and_login(
    engine: Engine, client: TestClient, *, phone: str, role: str
) -> None:
    with Session(engine) as session:
        user = User(
            name=f"{role.title()} User",
            phone=phone,
            email=None,
            password_hash=hash_password("StrongPassword!123"),
            role=role,
            status="active",
        )
        session.add(user)
        session.commit()

    res = client.post(
        "/api/v1/auth/login",
        json={"identifier": phone, "password": "StrongPassword!123"},
        headers=CSRF_HEADERS,
    )
    assert res.status_code == 200


def test_imagekit_auth_requires_admin_and_returns_valid_hmac_signature(
    clean_db: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("IMAGEKIT_PUBLIC_KEY", "public_test_key_123")
    monkeypatch.setenv("IMAGEKIT_PRIVATE_KEY", "private_test_secret_abc")
    monkeypatch.setenv("IMAGEKIT_URL_ENDPOINT", "https://ik.imagekit.io/annapurnatest")
    get_settings.cache_clear()

    try:
        unauth_client = _make_client(clean_db)
        unauth = unauth_client.post(
            "/api/v1/admin/media/imagekit-auth", json={}, headers=CSRF_HEADERS
        )
        assert unauth.status_code == 401

        cust_client = _make_client(clean_db)
        _seed_user_and_login(
            clean_db, cust_client, phone="+919800000222", role="customer"
        )
        cust_res = cust_client.post(
            "/api/v1/admin/media/imagekit-auth", json={}, headers=CSRF_HEADERS
        )
        assert cust_res.status_code == 403

        admin_client = _make_client(clean_db)
        _seed_user_and_login(
            clean_db, admin_client, phone="+919800000111", role="admin"
        )
        before = int(time.time())
        admin_res = admin_client.post(
            "/api/v1/admin/media/imagekit-auth", json={}, headers=CSRF_HEADERS
        )
        after = int(time.time())
        assert admin_res.status_code == 200

        body = admin_res.json()
        assert "private_key" not in body
        assert "private_test_secret_abc" not in admin_res.text
        assert body["public_key"] == "public_test_key_123"
        assert body["url_endpoint"] == "https://ik.imagekit.io/annapurnatest"
        assert body["folder"] == "/annapurna/products"
        assert before + 595 <= body["expire"] <= after + 605

        expected_sig = hmac.new(
            b"private_test_secret_abc",
            f"{body['token']}{body['expire']}".encode(),
            hashlib.sha1,
        ).hexdigest()
        assert body["signature"] == expected_sig
    finally:
        get_settings.cache_clear()


def test_imagekit_auth_fails_clearly_when_unconfigured(
    clean_db: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("IMAGEKIT_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("IMAGEKIT_PRIVATE_KEY", raising=False)
    monkeypatch.delenv("IMAGEKIT_URL_ENDPOINT", raising=False)
    get_settings.cache_clear()

    try:
        admin_client = _make_client(clean_db)
        _seed_user_and_login(
            clean_db, admin_client, phone="+919800000333", role="admin"
        )
        res = admin_client.post(
            "/api/v1/admin/media/imagekit-auth", json={}, headers=CSRF_HEADERS
        )
        assert res.status_code == 503
        assert res.json()["error"]["code"] == "imagekit_not_configured"
    finally:
        get_settings.cache_clear()


def test_settings_redacts_imagekit_private_key() -> None:
    settings = Settings(
        imagekit_public_key="public_key_abc",
        imagekit_private_key="private_secret_never_log",
        imagekit_url_endpoint="https://ik.imagekit.io/demo",
    )
    summary = settings.safe_summary()
    assert summary["imagekit_private_key"] == "[REDACTED]"
    assert "private_secret_never_log" not in repr(settings)
