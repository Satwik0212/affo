"""Unit and contract tests for F39 security controls, privacy, and authorization."""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from starlette.requests import Request

from app.core.config import Settings
from app.core.csrf import verify_csrf_origin
from app.core.errors import DomainError
from app.core.logging import PIIRedactionFilter
from app.core.rate_limit import RateLimitPolicy, SlidingWindowRateLimiter, rate_limiter
from app.main import create_app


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
        "path": "/api/v1/profile",
        "headers": raw_headers,
        "client": (client_host, 12345),
    }
    return Request(scope)


def test_global_exception_envelopes_redact_sql_and_unexpected_errors() -> None:
    app = create_app()

    @app.get("/_test/integrity")
    def _integrity() -> None:
        raise IntegrityError("INSERT INTO users VALUES ('secret-sql')", {}, Exception("dup"))

    @app.get("/_test/boom")
    def _boom() -> None:
        raise RuntimeError("postgresql+psycopg://postgres:TopSecret99@db:5432/prod crashed")

    with TestClient(app, raise_server_exceptions=False) as client:
        # 404 HTTPException -> ApiErrorResponse
        r404 = client.get("/api/v1/does-not-exist-f39")
        assert r404.status_code == 404
        assert r404.json()["error"]["code"] == "not_found"
        assert r404.json()["error"]["request_id"]

        # 409 IntegrityError -> no SQL leaked
        r409 = client.get("/_test/integrity")
        assert r409.status_code == 409
        assert r409.json()["error"]["code"] == "conflict"
        assert "secret-sql" not in r409.text
        assert "INSERT INTO" not in r409.text

        # 500 Unexpected error -> no traceback or DB URL leaked
        r500 = client.get("/_test/boom")
        assert r500.status_code == 500
        assert r500.json()["error"]["code"] == "internal_error"
        assert r500.json()["error"]["message"] == "An unexpected error occurred."
        assert "TopSecret99" not in r500.text
        assert "RuntimeError" not in r500.text


def test_global_csrf_middleware_and_verify_csrf_origin() -> None:
    settings = Settings(
        app_env="development",
        cors_origins=["https://shop.annapurna.test"],
    )

    # Safe GET with session cookie allowed without Origin
    get_req = _make_request(method="GET", cookies={"affo_session": "tok"})
    verify_csrf_origin(get_req, settings)

    # Cookie-authenticated POST from real IP without Origin -> 403
    missing_req = _make_request(method="POST", cookies={"affo_session": "tok"})
    try:
        verify_csrf_origin(missing_req, settings)
        raise AssertionError("Expected DomainError")
    except DomainError as exc:
        assert exc.status_code == 403
        assert exc.code == "csrf_origin_missing"

    # Cookie-authenticated POST with evil Origin -> 403 via TestClient middleware
    app = create_app()
    with TestClient(app) as client:
        res = client.post(
            "/api/v1/profile/deletion-request",
            cookies={"affo_session": "fake-cookie"},
            headers={"Origin": "https://evil.example.com"},
        )
        assert res.status_code == 403
        assert res.json()["error"]["code"] == "csrf_origin_invalid"


def test_rate_limiter_window_reset_bounded_buckets_and_concurrency() -> None:
    fake_now = [100.0]
    limiter = SlidingWindowRateLimiter(max_buckets=2, time_fn=lambda: fake_now[0])
    policy = RateLimitPolicy(scope="login", max_requests=3, window_seconds=10)

    # Threshold enforcement
    assert limiter.check("login", "1.1.1.1", policy) == (True, 0)
    assert limiter.check("login", "1.1.1.1", policy) == (True, 0)
    assert limiter.check("login", "1.1.1.1", policy) == (True, 0)
    allowed, retry_after = limiter.check("login", "1.1.1.1", policy)
    assert allowed is False
    assert retry_after >= 1

    # Window reset after window_seconds
    fake_now[0] += 11.0
    assert limiter.check("login", "1.1.1.1", policy) == (True, 0)

    # Bounded bucket eviction keeps len(_buckets) <= max_buckets
    limiter.check("login", "2.2.2.2", policy)
    limiter.check("login", "3.3.3.3", policy)
    assert len(limiter._buckets) == 2

    # Concurrent calls remain exact
    conc_limiter = SlidingWindowRateLimiter()
    conc_policy = RateLimitPolicy(scope="register", max_requests=5, window_seconds=60)
    with ThreadPoolExecutor(max_workers=8) as executor:
        outcomes = list(
            executor.map(
                lambda _: conc_limiter.check("register", "9.9.9.9", conc_policy)[0],
                range(12),
            )
        )
    assert sum(1 for ok in outcomes if ok) == 5
    assert sum(1 for ok in outcomes if not ok) == 7


def test_login_rate_limit_returns_429_json_envelope() -> None:
    rate_limiter.clear()
    app = create_app()
    try:
        with TestClient(app) as client:
            for i in range(10):
                res = client.post(
                    "/api/v1/auth/login",
                    json={"identifier": f"user{i}@example.com", "password": "wrong"},
                    headers={"X-Forwarded-For": "198.51.100.77"},
                )
                assert res.status_code != 429

            blocked = client.post(
                "/api/v1/auth/login",
                json={"identifier": "user11@example.com", "password": "wrong"},
                headers={"X-Forwarded-For": "198.51.100.77"},
            )
            assert blocked.status_code == 429
            assert blocked.headers.get("Retry-After") is not None
            assert blocked.json()["error"]["code"] == "rate_limit_exceeded"
    finally:
        rate_limiter.clear()


def test_pii_redaction_filter_scrubs_secrets_and_pii() -> None:
    record = logging.LogRecord(
        name="test",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg="Auth failed for asha@example.com phone +919876543210 token=secret123",
        args=(),
        exc_info=None,
    )
    assert PIIRedactionFilter().filter(record) is True
    assert "asha@example.com" not in record.msg
    assert "9876543210" not in record.msg
    assert "secret123" not in record.msg
