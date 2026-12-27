"""Live PostgreSQL integration tests for secure admin CSV and ZIP data exports."""

from __future__ import annotations

import csv
import io
import uuid
import zipfile
from collections.abc import Generator, Iterator
from datetime import date, time

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.main import create_app
from app.models import (
    Address,
    AuditEvent,
    Category,
    DeliverySlot,
    InventoryBalance,
    Notification,
    Order,
    Product,
    ProductVariant,
    ServiceablePincode,
    User,
)
from scripts.create_owner import ensure_owner_user
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def _exports_pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping live PostgreSQL export tests."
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
def _exports_db_session(_exports_pg_engine: Engine) -> Generator[Session, None, None]:
    with _exports_pg_engine.connect() as connection:
        outer_tx = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer_tx.rollback()


def _make_client(session: Session) -> TestClient:
    app = create_app()

    def _override_db() -> Iterator[Session]:
        yield session

    app.dependency_overrides[get_db] = _override_db
    return TestClient(app)


def _create_admin_and_customer(session: Session) -> tuple[User, User]:
    admin, _ = ensure_owner_user(
        session,
        name="Export Owner",
        phone=f"99{uuid.uuid4().int % 10**8:08d}",
        email=f"export-owner-{uuid.uuid4().hex[:8]}@example.com",
        password="AdminPassword!123",
    )
    customer = User(
        name="=cmd|' /C calc'!A0 अन्नपूर्णा",
        phone=f"98{uuid.uuid4().int % 10**8:08d}",
        email=f"cust-{uuid.uuid4().hex[:8]}@example.com",
        password_hash="hashed_secret_password_value_never_export",
        role="customer",
        status="active",
    )
    session.add(customer)
    session.flush()
    return admin, customer


def _login_user(client: TestClient, *, identifier: str, password: str) -> None:
    res = client.post("/api/v1/auth/login", json={"identifier": identifier, "password": password})
    assert res.status_code == 200, res.text


def _parse_csv(raw_bytes: bytes) -> tuple[list[str], list[dict[str, str]]]:
    assert raw_bytes.startswith(b"\xef\xbb\xbf"), "Missing UTF-8 BOM for Excel compatibility"
    text = raw_bytes.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    assert reader.fieldnames is not None
    return list(reader.fieldnames), list(reader)


ALL_CSV_ENDPOINTS = [
    ("/api/v1/admin/exports/products.csv", "products.csv"),
    ("/api/v1/admin/exports/inventory.csv", "inventory.csv"),
    ("/api/v1/admin/exports/customers.csv", "customers.csv"),
    ("/api/v1/admin/exports/orders.csv", "orders.csv"),
    ("/api/v1/admin/exports/delivery-slots.csv", "delivery-slots.csv"),
    ("/api/v1/admin/exports/serviceability.csv", "serviceability.csv"),
    ("/api/v1/admin/exports/notifications.csv", "notifications.csv"),
    ("/api/v1/admin/exports/audit-events.csv", "audit-events.csv"),
]


def test_exports_require_admin_auth_401_and_403(
    _exports_db_session: Session,
) -> None:
    session = _exports_db_session
    _, customer = _create_admin_and_customer(session)
    # Set real password hash via auth register or direct hash? Register via API for customer login:
    client = _make_client(session)

    # 1. Unauthenticated -> 401
    all_routes = [
        *ALL_CSV_ENDPOINTS,
        ("/api/v1/admin/exports/all.zip", "annapurna-exports-all.zip"),
    ]
    for path, _ in all_routes:
        res = client.get(path)
        assert res.status_code == 401, f"Expected 401 for {path}, got {res.status_code}"

    # 2. Customer -> 403
    cust_phone = f"97{uuid.uuid4().int % 10**8:08d}"
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Regular Customer",
            "phone": cust_phone,
            "password": "CustomerPassword!123",
        },
    )
    assert reg.status_code == 201
    for path, _ in all_routes:
        res = client.get(path)
        assert res.status_code == 403, f"Expected 403 for {path}, got {res.status_code}"
    assert customer.id is not None


def test_admin_can_export_all_csvs_with_security_headers_unicode_escaping_and_audit(
    _exports_db_session: Session,
) -> None:
    session = _exports_db_session
    admin, customer = _create_admin_and_customer(session)

    category = Category(name="ताज़ी सब्ज़ियाँ", slug=f"fresh-{uuid.uuid4().hex[:6]}", is_active=True)
    session.add(category)
    session.flush()

    product = Product(
        category_id=category.id,
        name="+अन्नपूर्णा टमाटर",
        slug=f"tomato-{uuid.uuid4().hex[:6]}",
        status="active",
        is_featured=True,
    )
    session.add(product)
    session.flush()

    variant = ProductVariant(
        product_id=product.id,
        sku=f"SKU-{uuid.uuid4().hex[:6]}",
        label="500 g",
        unit="500 g",
        price_minor=4500,
        compare_at_price_minor=6000,
        currency="INR",
        is_active=True,
    )
    session.add(variant)
    session.flush()

    balance = InventoryBalance(variant_id=variant.id, on_hand=20, reserved=3)
    session.add(balance)

    addr = Address(
        user_id=customer.id,
        recipient_name="Test User",
        phone=customer.phone,
        line1="12 Farm Road",
        locality="Sector 14",
        city="Gurugram",
        pincode="122001",
        is_default=True,
    )
    session.add(addr)
    session.flush()

    slot = DeliverySlot(
        slot_date=date(2026, 12, 28),
        label="@Morning Slot",
        start_time=time(6, 0),
        end_time=time(9, 0),
        cutoff_time=time(5, 0),
        capacity=25,
        reserved_count=2,
        is_active=True,
        notes="-Keep chilled",
    )
    session.add(slot)
    session.flush()

    pin = ServiceablePincode(
        pincode="122001",
        city="Gurugram",
        state="Haryana",
        is_active=True,
        min_order_minor=19900,
        delivery_fee_minor=2900,
        notes="=HYPERLINK(\"http://evil\",\"click\")",
    )
    session.add(pin)

    order = Order(
        order_number=f"ORD-{uuid.uuid4().hex[:8].upper()}",
        user_id=customer.id,
        slot_id=slot.id,
        slot_snapshot={
            "label": slot.label,
            "slot_date": "2026-12-28",
            "start_time": "06:00",
            "end_time": "09:00",
        },
        status="confirmed",
        payment_status="cod_pending",
        payment_method="cod",
        currency="INR",
        subtotal_minor=9000,
        discount_minor=0,
        delivery_fee_minor=2900,
        tax_minor=0,
        total_minor=11900,
        wallet_applied_minor=0,
        amount_due_minor=11900,
        address_snapshot={"line1": addr.line1, "pincode": addr.pincode},
    )
    session.add(order)

    notif = Notification(
        user_id=admin.id,
        channel="in_app",
        title="Low Stock Alert",
        body="Stock is below threshold.",
        is_read=False,
    )
    session.add(notif)

    secret_audit = AuditEvent(
        actor_user_id=admin.id,
        action="test.sensitive",
        entity_type="user",
        entity_id=str(customer.id),
        payload={
            "password": "PlaintextSecretPassword",
            "password_hash": "argon2_hash_secret",
            "token": "Bearer super_secret_token",
            "note": "ok",
        },
    )
    session.add(secret_audit)
    session.flush()

    client = _make_client(session)
    _login_user(client, identifier=admin.phone, password="AdminPassword!123")

    for path, expected_filename in ALL_CSV_ENDPOINTS:
        res = client.get(path)
        assert res.status_code == 200, f"Failed {path}: {res.text}"
        assert res.headers["content-type"].startswith("text/csv")
        assert "charset=utf-8" in res.headers["content-type"].lower()
        assert f'filename="{expected_filename}"' in res.headers["content-disposition"]
        assert res.headers["x-content-type-options"] == "nosniff"

        raw_text = res.content.decode("utf-8-sig")
        assert "hashed_secret_password_value_never_export" not in raw_text
        assert "PlaintextSecretPassword" not in raw_text
        assert "super_secret_token" not in raw_text

    # Verify Products CSV: Unicode, formula escaping, currency display, timezone-aware timestamp
    prod_res = client.get("/api/v1/admin/exports/products.csv", params={"status": "active"})
    prod_headers, prod_rows = _parse_csv(prod_res.content)
    assert "product_id" in prod_headers and "price_display" in prod_headers
    matched_prod = next(r for r in prod_rows if r["product_id"] == str(product.id))
    assert matched_prod["product_name"] == "'+अन्नपूर्णा टमाटर"
    assert matched_prod["category_name"] == "ताज़ी सब्ज़ियाँ"
    assert matched_prod["price_minor"] == "4500"
    assert matched_prod["price_display"] == "45.00"
    assert "+00:00" in matched_prod["created_at"]

    # Verify Customers CSV: formula escaping + no password_hash column
    cust_headers, cust_rows = _parse_csv(client.get("/api/v1/admin/exports/customers.csv").content)
    assert "password" not in cust_headers and "password_hash" not in cust_headers
    matched_cust = next(r for r in cust_rows if r["customer_id"] == str(customer.id))
    assert matched_cust["name"].startswith("'=cmd")

    # Verify Serviceability CSV: formula escaping
    _, pin_rows = _parse_csv(
        client.get("/api/v1/admin/exports/serviceability.csv", params={"pincode": "122001"}).content
    )
    assert len(pin_rows) == 1
    assert pin_rows[0]["notes"].startswith("'=HYPERLINK")

    # Verify Audit Events CSV: redacted payload
    audit_res = client.get(
        "/api/v1/admin/exports/audit-events.csv",
        params={"action": "test.sensitive"},
    )
    _, audit_rows = _parse_csv(audit_res.content)
    assert len(audit_rows) == 1
    assert "[REDACTED]" in audit_rows[0]["payload_json"]
    assert "PlaintextSecretPassword" not in audit_rows[0]["payload_json"]

    # Verify admin.export audit events were recorded with required metadata
    export_audits = list(
        session.scalars(select(AuditEvent).where(AuditEvent.action == "admin.export"))
    )
    assert len(export_audits) >= len(ALL_CSV_ENDPOINTS)
    sample_payload = export_audits[-1].payload
    assert sample_payload["admin_user_id"] == str(admin.id)
    assert "export_type" in sample_payload
    assert "row_count" in sample_payload
    assert "timestamp" in sample_payload


def test_exports_filters_empty_csv_zip_and_large_stream(
    _exports_db_session: Session,
) -> None:
    session = _exports_db_session
    admin, _ = _create_admin_and_customer(session)

    # Create 550 products (> STREAM_CHUNK_SIZE of 500) to exercise multi-chunk streaming
    cat = Category(name="Bulk Greens", slug=f"bulk-{uuid.uuid4().hex[:6]}", is_active=True)
    session.add(cat)
    session.flush()
    products = [
        Product(
            category_id=cat.id,
            name=f"Bulk Item {i:03d}",
            slug=f"bulk-item-{i:03d}-{uuid.uuid4().hex[:6]}",
            status="active",
        )
        for i in range(550)
    ]
    session.add_all(products)
    session.flush()

    client = _make_client(session)
    _login_user(client, identifier=admin.phone, password="AdminPassword!123")

    # Empty result filter returns valid CSV with header row
    empty_res = client.get("/api/v1/admin/exports/orders.csv", params={"status": "failed"})
    assert empty_res.status_code == 200
    headers, rows = _parse_csv(empty_res.content)
    assert "order_id" in headers
    assert rows == []

    # Large dataset (> 500 rows) streams cleanly
    bulk_res = client.get("/api/v1/admin/exports/products.csv", params={"category_id": str(cat.id)})
    assert bulk_res.status_code == 200
    _, bulk_rows = _parse_csv(bulk_res.content)
    assert len(bulk_rows) == 550

    # ZIP export contains all 8 CSVs
    zip_res = client.get("/api/v1/admin/exports/all.zip")
    assert zip_res.status_code == 200
    assert zip_res.headers["content-type"] == "application/zip"
    assert 'filename="annapurna-exports-all.zip"' in zip_res.headers["content-disposition"]
    assert zip_res.headers["x-content-type-options"] == "nosniff"

    with zipfile.ZipFile(io.BytesIO(zip_res.content), "r") as zf:
        names = set(zf.namelist())
        expected_names = {filename for _, filename in ALL_CSV_ENDPOINTS}
        assert names == expected_names
        for name in expected_names:
            csv_headers, _ = _parse_csv(zf.read(name))
            assert len(csv_headers) >= 5

    # Invalid date range -> 422
    bad_range = client.get(
        "/api/v1/admin/exports/orders.csv",
        params={"start_date": "2026-12-30", "end_date": "2026-12-01"},
    )
    assert bad_range.status_code == 422
