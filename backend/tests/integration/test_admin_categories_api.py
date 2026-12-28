"""Live PostgreSQL integration tests for admin category management."""

from __future__ import annotations

import uuid
from collections.abc import Generator, Iterator

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.main import create_app
from app.models import Category, User
from scripts.create_owner import ensure_owner_user
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def _categories_pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping live PostgreSQL category tests."
        )

    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")
    engine = create_engine(test_db_url, pool_pre_ping=True)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def client(_categories_pg_engine: Engine) -> Iterator[TestClient]:
    connection = _categories_pg_engine.connect()
    tx = connection.begin()
    session = Session(bind=connection, expire_on_commit=False)

    app = create_app()

    def _override_get_db() -> Iterator[Session]:
        yield session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        session.close()
        tx.rollback()
        connection.close()


def _login_as(client: TestClient, session: Session, *, role: str) -> None:
    phone = f"+9198{uuid.uuid4().int % 10**8:08d}"
    email = f"{role}-{uuid.uuid4().hex[:8]}@example.com"
    password = f"Pass!{uuid.uuid4().hex[:10]}"
    if role == "admin":
        ensure_owner_user(
            session,
            name="Admin Tester",
            phone=phone,
            email=email,
            password=password,
        )
    else:
        res = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Customer Tester",
                "phone": phone,
                "email": email,
                "password": password,
            },
        )
        assert res.status_code in (200, 201), res.text
        user = session.scalar(select(User).where(User.phone == phone))
        assert user is not None

    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": phone, "password": password},
    )
    assert login_res.status_code == 200, login_res.text


def test_admin_categories_require_admin_auth(client: TestClient) -> None:
    assert client.get("/api/v1/admin/categories").status_code == 401
    assert client.post("/api/v1/admin/categories", json={"name": "Fresh Fruits"}).status_code == 401

    session = next(client.app.dependency_overrides[get_db]())  # type: ignore[index]
    _login_as(client, session, role="customer")
    assert client.get("/api/v1/admin/categories").status_code == 403
    assert client.post("/api/v1/admin/categories", json={"name": "Fresh Fruits"}).status_code == 403


def test_admin_can_create_category_and_use_it_for_product(client: TestClient) -> None:
    session = next(client.app.dependency_overrides[get_db]())  # type: ignore[index]
    _login_as(client, session, role="admin")

    unique_name = f"Fresh Fruits {uuid.uuid4().hex[:6]}"
    create_res = client.post(
        "/api/v1/admin/categories",
        json={"name": f"  {unique_name}  "},
    )
    assert create_res.status_code == 201, create_res.text
    created = create_res.json()
    assert created["name"] == unique_name
    assert created["slug"]
    assert created["id"]

    public_res = client.get("/api/v1/categories")
    assert public_res.status_code == 200, public_res.text
    assert any(item["id"] == created["id"] for item in public_res.json()["items"])

    admin_res = client.get("/api/v1/admin/categories")
    assert admin_res.status_code == 200, admin_res.text
    assert any(item["id"] == created["id"] for item in admin_res.json()["items"])

    # Duplicate case-insensitive name returns 409
    dup_res = client.post(
        "/api/v1/admin/categories",
        json={"name": unique_name.lower()},
    )
    assert dup_res.status_code == 409, dup_res.text

    # Whitespace-only name returns 422
    blank_res = client.post(
        "/api/v1/admin/categories",
        json={"name": "   "},
    )
    assert blank_res.status_code == 422, blank_res.text

    # Newly created category can be used immediately to create a product
    prod_res = client.post(
        "/api/v1/admin/products",
        json={
            "name": "Kashmiri Apples",
            "description": "Fresh apples",
            "category_id": created["id"],
            "unit": "1 kg",
            "price_minor": 10000,
            "is_active": True,
        },
    )
    assert prod_res.status_code == 201, prod_res.text
    assert prod_res.json()["category"]["id"] == created["id"]
    assert (
        session.scalar(select(Category).where(Category.id == uuid.UUID(created["id"]))) is not None
    )
