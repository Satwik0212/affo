"""Live PostgreSQL integration tests for F20 admin inventory operations."""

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
from app.models import (
    Category,
    InventoryBalance,
    InventoryMovement,
    Product,
    ProductVariant,
    User,
)
from scripts.create_owner import ensure_owner_user
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def _f20_pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping live PostgreSQL F20 inventory tests."
        )

    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def _f20_db_session(_f20_pg_engine: Engine) -> Generator[Session, None, None]:
    with _f20_pg_engine.connect() as connection:
        outer_tx = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer_tx.rollback()


def _seed_variant(
    session: Session,
    *,
    product_name: str,
    on_hand: int | None,
    reserved: int = 0,
) -> ProductVariant:
    category = Category(name="F20 Greens", slug=f"f20-cat-{uuid.uuid4().hex[:8]}")
    session.add(category)
    session.flush()

    product = Product(
        category_id=category.id,
        name=product_name,
        slug=f"f20-prod-{uuid.uuid4().hex[:8]}",
        status="active",
    )
    session.add(product)
    session.flush()

    variant = ProductVariant(
        product_id=product.id,
        sku=f"F20-{uuid.uuid4().hex[:8].upper()}",
        label="500 g",
        unit="500 g",
        price_minor=9000,
    )
    session.add(variant)
    session.flush()

    if on_hand is not None:
        session.add(InventoryBalance(variant_id=variant.id, on_hand=on_hand, reserved=reserved))
        session.flush()
    return variant


def test_live_admin_inventory_pagination_low_stock_adjustments_and_movements(
    _f20_db_session: Session,
) -> None:
    owner_phone = f"+9199{uuid.uuid4().int % 100_000_000:08d}"
    owner_password = f"OwnerPass-{uuid.uuid4().hex[:8]}"
    owner, _ = ensure_owner_user(
        _f20_db_session,
        name="F20 Owner",
        phone=owner_phone,
        email=f"f20-owner-{uuid.uuid4().hex[:6]}@example.com",
        password=owner_password,
    )
    assert isinstance(owner, User)

    v_low = _seed_variant(_f20_db_session, product_name="A-F20 Spinach", on_hand=7, reserved=4)
    v_zero = _seed_variant(_f20_db_session, product_name="B-F20 Coriander", on_hand=None)
    v_high = _seed_variant(_f20_db_session, product_name="C-F20 Tomatoes", on_hand=30, reserved=5)

    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield _f20_db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        # Unauthenticated requests -> 401
        assert client.get("/api/v1/admin/inventory").status_code == 401
        assert client.get(f"/api/v1/admin/inventory/{v_low.id}/movements").status_code == 401
        assert (
            client.post(
                "/api/v1/admin/inventory/adjustments",
                json={"variant_id": str(v_low.id), "delta": 5, "reason": "Restock"},
            ).status_code
            == 401
        )

        # Customer gets 403
        cust_phone = f"+9198{uuid.uuid4().int % 100_000_000:08d}"
        assert (
            client.post(
                "/api/v1/auth/register",
                json={
                    "name": "F20 Customer",
                    "phone": cust_phone,
                    "password": "CustomerPassword123",
                },
            ).status_code
            == 201
        )
        assert client.get("/api/v1/admin/inventory").status_code == 403
        assert client.get(f"/api/v1/admin/inventory/{v_low.id}/movements").status_code == 403

        # Admin login
        login_res = client.post(
            "/api/v1/auth/login",
            json={"identifier": owner_phone, "password": owner_password},
        )
        assert login_res.status_code == 200
        assert login_res.json()["role"] == "admin"

        # Paginated listing (limit=2 -> page 1 + cursor -> page 2)
        page1 = client.get("/api/v1/admin/inventory?limit=2")
        assert page1.status_code == 200
        p1_data = page1.json()
        assert len(p1_data["items"]) == 2
        assert p1_data["has_more"] is True
        assert p1_data["next_cursor"] is not None

        page2 = client.get(f"/api/v1/admin/inventory?limit=2&cursor={p1_data['next_cursor']}")
        assert page2.status_code == 200
        p2_data = page2.json()
        assert len(p2_data["items"]) >= 1

        # Low-stock filtering (available <= 5 includes v_low (3) and v_zero (0),
        # excludes v_high (25))
        low_res = client.get("/api/v1/admin/inventory?low_stock=true&threshold=5&limit=100")
        assert low_res.status_code == 200
        low_ids = {item["variant_id"] for item in low_res.json()["items"]}
        assert str(v_low.id) in low_ids
        assert str(v_zero.id) in low_ids
        assert str(v_high.id) not in low_ids

        # Adjustment on variant with no existing InventoryBalance row initializes balance
        adj1 = client.post(
            "/api/v1/admin/inventory/adjustments",
            json={"variant_id": str(v_zero.id), "delta": 12, "reason": "Morning harvest"},
        )
        assert adj1.status_code == 200
        assert adj1.json()["on_hand"] == 12
        assert adj1.json()["reserved"] == 0
        assert adj1.json()["available"] == 12

        # Negative adjustment below reserved -> 409
        bad_adj = client.post(
            "/api/v1/admin/inventory/adjustments",
            json={"variant_id": str(v_low.id), "delta": -4, "reason": "Spoilage"},
        )
        assert bad_adj.status_code == 409

        # Zero delta / blank reason -> 422
        assert (
            client.post(
                "/api/v1/admin/inventory/adjustments",
                json={"variant_id": str(v_low.id), "delta": 0, "reason": "Noop"},
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/admin/inventory/adjustments",
                json={"variant_id": str(v_low.id), "delta": 1, "reason": "   "},
            ).status_code
            == 422
        )

        # Second adjustment on v_zero + movement history pagination
        adj2 = client.post(
            "/api/v1/admin/inventory/adjustments",
            json={"variant_id": str(v_zero.id), "delta": -2, "reason": "Quality cull"},
        )
        assert adj2.status_code == 200
        assert adj2.json()["on_hand"] == 10

        mov_p1 = client.get(f"/api/v1/admin/inventory/{v_zero.id}/movements?limit=1")
        assert mov_p1.status_code == 200
        m1 = mov_p1.json()
        assert len(m1["items"]) == 1
        assert m1["has_more"] is True

        mov_p2 = client.get(
            f"/api/v1/admin/inventory/{v_zero.id}/movements?limit=1&cursor={m1['next_cursor']}"
        )
        assert mov_p2.status_code == 200
        m2 = mov_p2.json()
        assert len(m2["items"]) == 1
        assert m2["has_more"] is False
        assert m1["items"][0]["id"] != m2["items"][0]["id"]
        assert {m1["items"][0]["delta_on_hand"], m2["items"][0]["delta_on_hand"]} == {12, -2}

        # Verify DB movement count matches
        db_movements = _f20_db_session.scalars(
            select(InventoryMovement).where(InventoryMovement.variant_id == v_zero.id)
        ).all()
        assert len(db_movements) == 2
