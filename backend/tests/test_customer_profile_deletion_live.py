"""Live PostgreSQL HTTP and concurrency tests for F09 profile and deletion requests."""

import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import get_db
from app.main import create_app
from app.models.address import Address
from app.models.deletion_request import DeletionRequest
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
def clean_f09_db(pg_engine: Engine) -> Generator[None, None, None]:
    def _truncate() -> None:
        with Session(pg_engine) as session:
            session.execute(delete(DeletionRequest))
            session.execute(delete(UserSession))
            session.execute(delete(Address))
            session.execute(delete(User))
            session.commit()

    _truncate()
    yield
    _truncate()


def _make_client(pg_engine: Engine, cookies: dict[str, str] | None = None) -> TestClient:
    app = create_app()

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
    client = TestClient(app)
    if cookies:
        client.cookies.update(cookies)
    return client


def _seed_customer(
    pg_engine: Engine,
    *,
    name: str,
    phone: str,
    email: str | None,
) -> dict[str, str]:
    with Session(pg_engine) as session:
        user = User(
            name=name,
            phone=phone,
            email=email,
            password_hash=hash_password("StrongPass123!"),
            role="customer",
            status="active",
        )
        session.add(user)
        session.commit()
        return {"id": str(user.id), "phone": user.phone}


def _login(pg_engine: Engine, identifier: str) -> TestClient:
    client = _make_client(pg_engine)
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": identifier, "password": "StrongPass123!"},
        headers=CSRF_HEADERS,
    )
    assert resp.status_code == 200, resp.text
    return client


def test_profile_read_update_allowlist_normalization_and_email_clearing(
    pg_engine: Engine,
    clean_f09_db: None,
) -> None:
    anon = _make_client(pg_engine)
    assert anon.get("/api/v1/me").status_code == 401
    assert anon.patch("/api/v1/me", json={"name": "X"}, headers=CSRF_HEADERS).status_code == 401
    assert anon.get("/api/v1/me/deletion-requests").status_code == 401
    assert anon.post("/api/v1/me/deletion-requests", headers=CSRF_HEADERS).status_code == 401

    seeded = _seed_customer(
        pg_engine,
        name="Asha Rao",
        phone="+919876543210",
        email="asha@annapurna.test",
    )
    client = _login(pg_engine, seeded["phone"])

    me = client.get("/api/v1/me")
    assert me.status_code == 200
    me_body = me.json()
    assert me_body["name"] == "Asha Rao"
    assert me_body["email"] == "asha@annapurna.test"
    assert me_body["phone"] == "+919876543210"
    assert "password_hash" not in me_body

    extra_field = client.patch(
        "/api/v1/me",
        json={"name": "Asha", "role": "admin"},
        headers=CSRF_HEADERS,
    )
    assert extra_field.status_code == 422

    bad_phone = client.patch(
        "/api/v1/me",
        json={"phone": "not-a-phone"},
        headers=CSRF_HEADERS,
    )
    assert bad_phone.status_code == 422

    null_phone = client.patch(
        "/api/v1/me",
        json={"phone": None},
        headers=CSRF_HEADERS,
    )
    assert null_phone.status_code == 422

    bad_email = client.patch(
        "/api/v1/me",
        json={"email": "invalid-email"},
        headers=CSRF_HEADERS,
    )
    assert bad_email.status_code == 422

    normalized_update = client.patch(
        "/api/v1/me",
        json={"name": "  Asha K  ", "phone": " 9876500001 "},
        headers=CSRF_HEADERS,
    )
    assert normalized_update.status_code == 200
    assert normalized_update.json()["name"] == "Asha K"
    assert normalized_update.json()["phone"] == "+919876500001"

    cleared_email = client.patch(
        "/api/v1/me",
        json={"email": None},
        headers=CSRF_HEADERS,
    )
    assert cleared_email.status_code == 200
    assert cleared_email.json()["email"] is None

    with Session(pg_engine) as session:
        user = session.get(User, uuid.UUID(seeded["id"]))
        assert user is not None
        assert user.name == "Asha K"
        assert user.phone == "+919876500001"
        assert user.email is None


def test_profile_duplicate_phone_email_conflicts_and_concurrent_race(
    pg_engine: Engine,
    clean_f09_db: None,
) -> None:
    user_a = _seed_customer(
        pg_engine,
        name="User A",
        phone="+919800000001",
        email="usera@annapurna.test",
    )
    user_b = _seed_customer(
        pg_engine,
        name="User B",
        phone="+919800000002",
        email="userb@annapurna.test",
    )
    user_c = _seed_customer(
        pg_engine,
        name="User C",
        phone="+919800000003",
        email="userc@annapurna.test",
    )

    client_a = _login(pg_engine, user_a["phone"])
    assert (
        client_a.patch(
            "/api/v1/me",
            json={"phone": "9800000002"},
            headers=CSRF_HEADERS,
        ).status_code
        == 409
    )
    assert (
        client_a.patch(
            "/api/v1/me",
            json={"email": "USERB@annapurna.test"},
            headers=CSRF_HEADERS,
        ).status_code
        == 409
    )

    client_b = _login(pg_engine, user_b["phone"])
    client_c = _login(pg_engine, user_c["phone"])
    cookies_b = dict(client_b.cookies)
    cookies_c = dict(client_c.cookies)

    def _claim_email(cookies: dict[str, str]) -> int:
        c = _make_client(pg_engine, cookies=cookies)
        return c.patch(
            "/api/v1/me",
            json={"email": "shared-target@annapurna.test"},
            headers=CSRF_HEADERS,
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        email_codes = list(pool.map(_claim_email, [cookies_b, cookies_c]))
    assert sorted(email_codes) == [200, 409]

    def _claim_phone(cookies: dict[str, str]) -> int:
        c = _make_client(pg_engine, cookies=cookies)
        return c.patch(
            "/api/v1/me",
            json={"phone": "9800099999"},
            headers=CSRF_HEADERS,
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        phone_codes = list(pool.map(_claim_phone, [cookies_b, cookies_c]))
    assert sorted(phone_codes) == [200, 409]


def test_deletion_request_idempotency_concurrency_visibility_and_no_pii_wipe(
    pg_engine: Engine,
    clean_f09_db: None,
) -> None:
    user_a = _seed_customer(
        pg_engine,
        name="Owner A",
        phone="+919811111111",
        email="ownera@annapurna.test",
    )
    user_b = _seed_customer(
        pg_engine,
        name="Other B",
        phone="+919822222222",
        email="otherb@annapurna.test",
    )

    client_a = _login(pg_engine, user_a["phone"])
    cookies_a = dict(client_a.cookies)

    def _submit_deletion(_: int) -> tuple[int, str]:
        c = _make_client(pg_engine, cookies=cookies_a)
        resp = c.post("/api/v1/me/deletion-requests", headers=CSRF_HEADERS)
        return resp.status_code, resp.json()["request_id"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(_submit_deletion, range(4)))

    assert all(code == 200 for code, _ in results)
    request_ids = {req_id for _, req_id in results}
    assert len(request_ids) == 1
    req_id = next(iter(request_ids))

    listed_a = client_a.get("/api/v1/me/deletion-requests")
    assert listed_a.status_code == 200
    assert len(listed_a.json()) == 1
    assert listed_a.json()[0]["request_id"] == req_id
    assert listed_a.json()[0]["status"] == "pending"
    assert listed_a.json()[0]["resolved_at"] is None

    detail_a = client_a.get(f"/api/v1/me/deletion-requests/{req_id}")
    assert detail_a.status_code == 200
    assert detail_a.json()["request_id"] == req_id
    assert detail_a.json()["status"] == "pending"

    assert client_a.get("/api/v1/me/deletion-requests/not-a-uuid").status_code == 404

    client_b = _login(pg_engine, user_b["phone"])
    assert client_b.get("/api/v1/me/deletion-requests").json() == []
    assert client_b.get(f"/api/v1/me/deletion-requests/{req_id}").status_code == 404

    with Session(pg_engine) as session:
        rows = list(
            session.scalars(
                select(DeletionRequest).where(
                    DeletionRequest.user_id == uuid.UUID(user_a["id"])
                )
            )
        )
        assert len(rows) == 1
        owner = session.get(User, uuid.UUID(user_a["id"]))
        assert owner is not None
        assert owner.status == "active"
        assert owner.name == "Owner A"
        assert owner.phone == "+919811111111"
        assert owner.email == "ownera@annapurna.test"
