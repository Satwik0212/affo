"""Unit tests for production config, security hardening, and operations."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import Settings
from app.core.csrf import verify_csrf_origin
from app.core.errors import DomainError
from app.core.headers import SecurityHeadersMiddleware, apply_security_headers
from app.core.health import check_database_readiness
from app.core.logging import PIIRedactionFilter, redact_sensitive_text
from app.core.rate_limit import RATE_LIMIT_POLICIES, enforce_rate_limit, rate_limiter
from app.core.security import delete_session_cookie
from app.dependencies.health import require_database_readiness
from scripts.create_owner import ensure_owner_user
from scripts.create_owner import main as create_owner_main
from workers.reservation_expiry import expire_stale_reservations


def _make_request(
    *,
    method: str = "POST",
    headers: dict[str, str] | None = None,
    cookies: dict[str, str] | None = None,
    client_host: str = "203.0.113.10",
) -> Request:
    raw_headers = [
        (k.lower().encode("latin-1"), v.encode("latin-1"))
        for k, v in (headers or {}).items()
    ]
    if cookies:
        cookie_header = "; ".join(f"{k}={v}" for k, v in cookies.items())
        raw_headers.append((b"cookie", cookie_header.encode("latin-1")))
    scope = {
        "type": "http",
        "method": method,
        "path": "/api/v1/test",
        "headers": raw_headers,
        "client": (client_host, 12345),
    }
    return Request(scope)


def test_production_config_rejects_missing_database_url() -> None:
    with pytest.raises(ValueError, match="DATABASE_URL"):
        Settings(
            app_env="production",
            database_url=None,
            cors_origins=["https://annapurna.example.com"],
        )


def test_production_config_rejects_localhost_cors() -> None:
    with pytest.raises(ValueError, match="Localhost CORS origin"):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://user:pass@db.internal:5432/app",
            cors_origins=["http://localhost:5173"],
        )


def test_production_config_rejects_empty_cors() -> None:
    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://user:pass@db.internal:5432/app",
            cors_origins=[],
        )


def test_production_config_disables_api_docs() -> None:
    settings = Settings(
        app_env="production",
        database_url="postgresql+psycopg://user:pass@db.internal:5432/app",
        cors_origins=["https://annapurna.example.com"],
    )
    assert settings.is_production is True
    assert settings.api_docs_enabled is False
    assert settings.fastapi_docs_kwargs == {
        "docs_url": None,
        "redoc_url": None,
        "openapi_url": None,
    }


def test_csrf_origin_protection() -> None:
    settings = Settings(
        app_env="development",
        cors_origins=["https://shop.annapurna.example"],
    )

    # Safe method with cookie is allowed without Origin.
    verify_csrf_origin(
        _make_request(method="GET", cookies={settings.session_cookie_name: "tok"}),
        settings=settings,
    )

    # Unauthenticated mutation without cookie is allowed without Origin.
    verify_csrf_origin(_make_request(method="POST"), settings=settings)

    # Cookie-authenticated mutation without Origin/Referer is rejected.
    with pytest.raises(DomainError) as missing_exc:
        verify_csrf_origin(
            _make_request(method="POST", cookies={settings.session_cookie_name: "tok"}),
            settings=settings,
        )
    assert missing_exc.value.status_code == 403

    # Cookie-authenticated mutation with untrusted Origin is rejected.
    with pytest.raises(DomainError) as invalid_exc:
        verify_csrf_origin(
            _make_request(
                method="POST",
                headers={"Origin": "https://evil.example"},
                cookies={settings.session_cookie_name: "tok"},
            ),
            settings=settings,
        )
    assert invalid_exc.value.status_code == 403

    # Cookie-authenticated mutation with trusted Origin succeeds.
    verify_csrf_origin(
        _make_request(
            method="POST",
            headers={"Origin": "https://shop.annapurna.example"},
            cookies={settings.session_cookie_name: "tok"},
        ),
        settings=settings,
    )


@pytest.mark.parametrize("scope", list(RATE_LIMIT_POLICIES.keys()))
def test_rate_limiting_enforces_limits(scope: str) -> None:
    rate_limiter.clear()
    policy = RATE_LIMIT_POLICIES[scope]
    req = _make_request(client_host="198.51.100.42")

    for _ in range(policy.max_requests):
        enforce_rate_limit(req, scope)

    with pytest.raises(HTTPException) as exc_info:
        enforce_rate_limit(req, scope)
    assert exc_info.value.status_code == 429
    assert exc_info.value.headers is not None
    assert "Retry-After" in exc_info.value.headers


def test_secure_cookie_deletion_attributes() -> None:
    settings = Settings(
        app_env="production",
        database_url="postgresql+psycopg://user:pass@db.internal:5432/app",
        cors_origins=["https://shop.annapurna.example"],
        cookie_domain=".annapurna.example",
    )
    response = Response()
    delete_session_cookie(response, settings)

    set_cookie = response.headers.get("set-cookie", "")
    assert "affo_session=" in set_cookie
    assert "Max-Age=0" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "Secure" in set_cookie
    assert "SameSite=lax" in set_cookie
    assert "Domain=.annapurna.example" in set_cookie


def test_security_response_headers_middleware() -> None:
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/ping")
    def ping() -> dict[str, str]:
        return {"ok": "true"}

    client = TestClient(app)
    res = client.get("/ping")
    assert res.status_code == 200
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "Content-Security-Policy" in res.headers

    prod_res = apply_security_headers(Response(), is_production=True)
    assert "Strict-Transport-Security" in prod_res.headers


def test_pii_and_secret_redaction_in_logs() -> None:
    raw = (
        "Login failed for email=alice@example.com phone=+919876543210 "
        "password=supersecret token=abc123 Bearer myjwttoken "
        "db=postgresql+psycopg://admin:dbpass@db.internal:5432/app"
    )
    redacted = redact_sensitive_text(raw)
    assert "supersecret" not in redacted
    assert "abc123" not in redacted
    assert "myjwttoken" not in redacted
    assert "dbpass" not in redacted
    assert "alice@example.com" not in redacted
    assert "+919876543210" not in redacted

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="token=%s",
        args=("secret_val",),
        exc_info=None,
    )
    assert PIIRedactionFilter().filter(record) is True
    assert "secret_val" not in record.getMessage()


def test_readiness_check_success_and_failure() -> None:
    ok_session = MagicMock()
    assert check_database_readiness(ok_session) == {"status": "ok", "database": "ok"}

    failing_session = MagicMock()
    failing_session.execute.side_effect = OperationalError("SELECT 1", {}, Exception("down"))
    with pytest.raises(RuntimeError, match="readiness"):
        check_database_readiness(failing_session)

    with pytest.raises(HTTPException) as exc_info:
        require_database_readiness(session=failing_session)
    assert exc_info.value.status_code == 503


def test_idempotent_owner_creation() -> None:
    session = MagicMock()
    session.execute.return_value.scalar_one_or_none.return_value = None

    user, created = ensure_owner_user(
        session,
        name="Store Owner",
        phone="+919999999999",
        password="StrongPassword!123",
        email="owner@annapurna.example",
    )
    assert created is True
    assert user.role == "admin"
    assert user.status == "active"
    session.add.assert_called_once_with(user)

    # Second call with existing user is idempotent.
    session.reset_mock()
    session.execute.return_value.scalar_one_or_none.return_value = user
    existing_user, created_again = ensure_owner_user(
        session,
        name="Store Owner",
        phone="+919999999999",
        password="StrongPassword!123",
    )
    assert created_again is False
    assert existing_user is user
    session.add.assert_not_called()

    # Missing credentials fail closed.
    assert create_owner_main(["--name", "", "--phone", "", "--password", ""]) == 1


def test_reservation_expiry_execution(monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime.now(UTC)
    session = MagicMock()
    calls: list[dict[str, object]] = []

    def _fake_expire(
        sess: object,
        *,
        now: datetime | None = None,
        fail_pending_orders: bool = True,
        limit: int = 100,
    ) -> int:
        calls.append(
            {
                "session": sess,
                "now": now,
                "fail_pending_orders": fail_pending_orders,
                "limit": limit,
            }
        )
        return 2

    monkeypatch.setattr(
        "workers.reservation_expiry.expire_stale_order_reservations",
        _fake_expire,
    )

    expired_count = expire_stale_reservations(session, now=now)
    assert expired_count == 2
    assert calls == [
        {
            "session": session,
            "now": now,
            "fail_pending_orders": True,
            "limit": 100,
        }
    ]
