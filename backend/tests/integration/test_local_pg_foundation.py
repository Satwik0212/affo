"""Live PostgreSQL foundation, migration idempotency, and API smoke tests."""

from __future__ import annotations

from collections.abc import Generator

import pytest
from alembic import command
from alembic.runtime.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, inspect, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.session import get_db
from app.main import create_app
from scripts.release_smoke_check import verify_single_alembic_head
from scripts.seed_demo_data import seed_dev_catalogue
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target

EXPECTED_TABLES = {
    "categories",
    "products",
    "product_variants",
    "product_media",
    "users",
    "addresses",
    "user_sessions",
    "deletion_requests",
    "carts",
    "cart_items",
    "inventory_balances",
    "inventory_movements",
    "checkout_quotes",
    "checkout_quote_items",
    "orders",
    "order_items",
    "order_status_events",
    "inventory_reservations",
    "payment_attempts",
    "payment_events",
    "idempotency_records",
    "reviews",
    "wallets",
    "wallet_transactions",
    "referral_codes",
    "referrals",
    "coupons",
    "notifications",
    "audit_events",
    "contact_requests",
}


@pytest.fixture(scope="module")
def _local_pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not configured; skipping local PG foundation tests.")

    assert_distinct_test_database_target(test_db_url, settings.database_url)
    cfg = _make_alembic_config(db_url=test_db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(test_db_url, pool_pre_ping=True)
    try:
        yield engine
    finally:
        engine.dispose()


def test_clean_migration_idempotency_and_schema_integrity(_local_pg_engine: Engine) -> None:
    settings = get_settings()
    cfg = _make_alembic_config(db_url=settings.test_database_url)

    head = verify_single_alembic_head()
    assert head == "0011_variant_compare_at_price"

    # Clean downgrade to base, upgrade to head, and idempotent second upgrade
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    command.upgrade(cfg, "head")

    with _local_pg_engine.connect() as conn:
        current = MigrationContext.configure(conn).get_current_revision()
    assert current == "0011_variant_compare_at_price"

    inspector = inspect(_local_pg_engine)
    table_names = set(inspector.get_table_names())
    assert EXPECTED_TABLES.issubset(table_names)

    # Verify constraints and indexes exist across key domain tables
    assert len(inspector.get_foreign_keys("orders")) >= 1
    assert len(inspector.get_unique_constraints("users")) >= 1
    assert len(inspector.get_check_constraints("wallets")) >= 1
    assert len(inspector.get_indexes("audit_events")) >= 1


def test_live_db_health_dev_seed_and_http_smoke(_local_pg_engine: Engine) -> None:
    session_factory = sessionmaker(
        bind=_local_pg_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
    with _local_pg_engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE inventory_balances, product_variants, products, categories "
                "RESTART IDENTITY CASCADE"
            )
        )

    with session_factory() as db:
        first_count = seed_dev_catalogue(db)
        second_count = seed_dev_catalogue(db)
        assert first_count == 2
        assert second_count == 0

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        assert client.get("/api/v1/health").status_code == 200
        assert client.get("/api/v1/health/ready").json() == {"status": "ok", "database": "ok"}

        cats = client.get("/api/v1/categories")
        assert cats.status_code == 200
        assert len(cats.json()["items"]) >= 2

        prods = client.get("/api/v1/products")
        assert prods.status_code == 200
        assert len(prods.json()["items"]) >= 2
