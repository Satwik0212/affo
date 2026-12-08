"""Live PostgreSQL integration tests for F21 admin analytics and reports."""

from __future__ import annotations

import csv
import io
import uuid
from collections.abc import Generator, Iterator
from datetime import UTC, datetime

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.main import create_app
from app.models import (
    Address,
    Category,
    Order,
    OrderItem,
    Product,
    ProductVariant,
    User,
)
from app.services import reports as reports_service
from scripts.create_owner import ensure_owner_user
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def _f21_pg_engine() -> Generator[Engine, None, None]:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping live PostgreSQL F21 report tests."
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
def _f21_db_session(_f21_pg_engine: Engine) -> Generator[Session, None, None]:
    with _f21_pg_engine.connect() as connection:
        outer_tx = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer_tx.rollback()


def _create_order(
    session: Session,
    *,
    user_id: uuid.UUID,
    address_id: uuid.UUID,
    variant: ProductVariant,
    product_name: str,
    status: str,
    payment_status: str,
    payment_method: str,
    total_minor: int,
    quantity: int,
    order_number: str | None = None,
    created_at: datetime,
) -> Order:
    order = Order(
        order_number=order_number or f"AFFO-{uuid.uuid4().hex[:8].upper()}",
        user_id=user_id,
        status=status,
        payment_method=payment_method,
        payment_status=payment_status,
        subtotal_minor=total_minor,
        discount_minor=0,
        delivery_fee_minor=0,
        tax_minor=0,
        total_minor=total_minor,
        wallet_applied_minor=0,
        amount_due_minor=0 if payment_status == "captured" else total_minor,
        currency="INR",
        address_snapshot={
            "address_id": str(address_id),
            "recipient_name": "F21 Customer",
            "phone": "+919800000001",
            "line1": "12 Farm Road",
            "locality": "Indiranagar",
            "city": "Bengaluru",
            "pincode": "560038",
        },
        created_at=created_at,
    )
    session.add(order)
    session.flush()

    session.add(
        OrderItem(
            order_id=order.id,
            variant_id=variant.id,
            name_snapshot=product_name,
            sku_snapshot=variant.sku,
            unit_snapshot=variant.unit,
            quantity=quantity,
            unit_price_minor=total_minor // quantity,
            line_total_minor=total_minor,
            currency="INR",
        )
    )
    session.flush()
    return order


def test_live_reports_revenue_accounting_ist_boundaries_trends_and_breakdowns(
    _f21_db_session: Session,
) -> None:
    owner_phone = f"+9199{uuid.uuid4().int % 100_000_000:08d}"
    owner_password = f"OwnerPass-{uuid.uuid4().hex[:8]}"
    ensure_owner_user(
        _f21_db_session,
        name="F21 Owner",
        phone=owner_phone,
        email=f"f21-owner-{uuid.uuid4().hex[:6]}@example.com",
        password=owner_password,
    )

    customer = User(
        name="F21 Customer",
        phone=f"+9198{uuid.uuid4().int % 100_000_000:08d}",
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaA",
        role="customer",
        status="active",
    )
    _f21_db_session.add(customer)
    _f21_db_session.flush()

    address = Address(
        user_id=customer.id,
        recipient_name="F21 Customer",
        phone=customer.phone,
        line1="12 Farm Road",
        locality="Indiranagar",
        city="Bengaluru",
        pincode="560038",
        is_default=True,
    )
    _f21_db_session.add(address)
    _f21_db_session.flush()

    cat = Category(name="F21 Fruits", slug=f"f21-fruits-{uuid.uuid4().hex[:6]}")
    _f21_db_session.add(cat)
    _f21_db_session.flush()

    prod_mango = Product(
        category_id=cat.id,
        name="F21 Alphonso Mango",
        slug=f"f21-mango-{uuid.uuid4().hex[:6]}",
        status="active",
    )
    prod_honey = Product(
        category_id=cat.id,
        name="F21 Forest Honey",
        slug=f"f21-honey-{uuid.uuid4().hex[:6]}",
        status="active",
    )
    _f21_db_session.add_all([prod_mango, prod_honey])
    _f21_db_session.flush()

    var_mango = ProductVariant(
        product_id=prod_mango.id,
        sku=f"F21M-{uuid.uuid4().hex[:6].upper()}",
        label="1 kg",
        unit="1 kg",
        price_minor=20000,
    )
    var_honey = ProductVariant(
        product_id=prod_honey.id,
        sku=f"F21H-{uuid.uuid4().hex[:6].upper()}",
        label="500 g",
        unit="500 g",
        price_minor=15000,
    )
    _f21_db_session.add_all([var_mango, var_honey])
    _f21_db_session.flush()

    # 2026-12-07T18:45:00Z == 2026-12-08 00:15:00 IST (belongs to 2026-12-08 IST, not 2026-12-07)
    ist_midnight_cross = datetime(2026, 12, 7, 18, 45, 0, tzinfo=UTC)
    day_8_afternoon = datetime(2026, 12, 8, 9, 0, 0, tzinfo=UTC)

    # 1. Captured online order -> included in gross, collected, net (20000)
    _create_order(
        _f21_db_session,
        user_id=customer.id,
        address_id=address.id,
        variant=var_mango,
        product_name=prod_mango.name,
        status="confirmed",
        payment_status="captured",
        payment_method="upi",
        total_minor=20000,
        quantity=1,
        created_at=ist_midnight_cross,
    )
    # 2. COD pending order -> included in gross (15000), EXCLUDED from collected/net
    _create_order(
        _f21_db_session,
        user_id=customer.id,
        address_id=address.id,
        variant=var_honey,
        product_name=prod_honey.name,
        status="confirmed",
        payment_status="cod_pending",
        payment_method="cod",
        total_minor=15000,
        quantity=1,
        created_at=day_8_afternoon,
    )
    # 3. Pending payment order -> included in gross (10000), EXCLUDED from collected/net
    _create_order(
        _f21_db_session,
        user_id=customer.id,
        address_id=address.id,
        variant=var_honey,
        product_name=prod_honey.name,
        status="pending_payment",
        payment_status="pending",
        payment_method="upi",
        total_minor=10000,
        quantity=1,
        created_at=day_8_afternoon,
    )
    # 4. Cancelled & failed orders -> EXCLUDED from gross, collected, net
    _create_order(
        _f21_db_session,
        user_id=customer.id,
        address_id=address.id,
        variant=var_mango,
        product_name=prod_mango.name,
        status="cancelled",
        payment_status="failed",
        payment_method="upi",
        total_minor=50000,
        quantity=2,
        created_at=day_8_afternoon,
    )
    _create_order(
        _f21_db_session,
        user_id=customer.id,
        address_id=address.id,
        variant=var_mango,
        product_name=prod_mango.name,
        status="failed",
        payment_status="failed",
        payment_method="upi",
        total_minor=40000,
        quantity=2,
        created_at=day_8_afternoon,
    )

    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield _f21_db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        # Unauthenticated -> 401
        assert client.get("/api/v1/admin/reports/summary").status_code == 401
        assert client.get("/api/v1/admin/reports/trends").status_code == 401
        assert client.get("/api/v1/admin/reports/breakdowns").status_code == 401

        login_res = client.post(
            "/api/v1/auth/login",
            json={"identifier": owner_phone, "password": owner_password},
        )
        assert login_res.status_code == 200

        # 2026-12-07 IST must have 0 orders (ist_midnight_cross belongs to 2026-12-08 IST)
        empty_res = client.get(
            "/api/v1/admin/reports/summary?start_date=2026-12-07&end_date=2026-12-07"
        )
        assert empty_res.status_code == 200
        assert empty_res.json()["total_orders"] == 0
        assert empty_res.json()["gross_revenue"]["amount_minor"] == 0
        assert empty_res.json()["collected_revenue"]["amount_minor"] == 0

        # 2026-12-08 IST summary:
        # gross = 20000 + 15000 + 10000 = 45000
        # collected = 20000 (captured only)
        # net = 20000 (refunds_represented=False)
        sum_res = client.get(
            "/api/v1/admin/reports/summary?start_date=2026-12-08&end_date=2026-12-08"
        )
        assert sum_res.status_code == 200
        s = sum_res.json()
        assert s["timezone"] == "Asia/Kolkata"
        assert s["total_orders"] == 5
        assert s["gross_revenue"]["amount_minor"] == 45000
        assert s["collected_revenue"]["amount_minor"] == 20000
        assert s["net_revenue"]["amount_minor"] == 20000
        assert s["total_revenue"]["amount_minor"] == 20000
        assert s["refunds_represented"] is False

        # Daily trends on 2026-12-08
        tr_res = client.get(
            "/api/v1/admin/reports/trends?granularity=daily&start_date=2026-12-08&end_date=2026-12-08"
        )
        assert tr_res.status_code == 200
        tr = tr_res.json()
        assert len(tr["points"]) == 1
        assert tr["points"][0]["bucket_start"] == "2026-12-08"
        assert tr["points"][0]["order_count"] == 5
        assert tr["points"][0]["gross_revenue"]["amount_minor"] == 45000
        assert tr["points"][0]["collected_revenue"]["amount_minor"] == 20000

        # Breakdowns on 2026-12-08
        bd_res = client.get(
            "/api/v1/admin/reports/breakdowns?start_date=2026-12-08&end_date=2026-12-08"
        )
        assert bd_res.status_code == 200
        bd = bd_res.json()
        assert bd["top_products"][0]["product_name"] == "F21 Alphonso Mango"
        assert bd["top_products"][0]["collected_revenue"]["amount_minor"] == 20000
        assert bd["categories"][0]["category_name"] == "F21 Fruits"
        status_map = {item["status"]: item["order_count"] for item in bd["order_statuses"]}
        assert status_map["confirmed"] == 2
        assert status_map["cancelled"] == 1
        assert status_map["failed"] == 1
        assert status_map["pending_payment"] == 1


def test_live_reports_csv_export_auth_date_filter_escaping_and_limit(
    _f21_db_session: Session,
    monkeypatch,
) -> None:
    owner_phone = f"+9199{uuid.uuid4().int % 100_000_000:08d}"
    owner_password = f"OwnerPass-{uuid.uuid4().hex[:8]}"
    ensure_owner_user(
        _f21_db_session,
        name="F21 CSV Owner",
        phone=owner_phone,
        email=f"f21-csv-owner-{uuid.uuid4().hex[:6]}@example.com",
        password=owner_password,
    )

    customer = User(
        name="F21 CSV Customer",
        phone=f"+9198{uuid.uuid4().int % 100_000_000:08d}",
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaA",
        role="customer",
        status="active",
    )
    _f21_db_session.add(customer)
    _f21_db_session.flush()

    address = Address(
        user_id=customer.id,
        recipient_name="F21 CSV Customer",
        phone=customer.phone,
        line1="12 Farm Road",
        locality="Indiranagar",
        city="Bengaluru",
        pincode="560038",
        is_default=True,
    )
    _f21_db_session.add(address)
    _f21_db_session.flush()

    cat = Category(name="F21 CSV Cat", slug=f"f21-csv-cat-{uuid.uuid4().hex[:6]}")
    _f21_db_session.add(cat)
    _f21_db_session.flush()

    prod = Product(
        category_id=cat.id,
        name="F21 CSV Product",
        slug=f"f21-csv-prod-{uuid.uuid4().hex[:6]}",
        status="active",
    )
    _f21_db_session.add(prod)
    _f21_db_session.flush()

    var = ProductVariant(
        product_id=prod.id,
        sku=f"F21C-{uuid.uuid4().hex[:6].upper()}",
        label="1 kg",
        unit="1 kg",
        price_minor=10000,
    )
    _f21_db_session.add(var)
    _f21_db_session.flush()

    # Create 3 orders across two distinct dates, including formula-injection order_number
    _create_order(
        _f21_db_session,
        user_id=customer.id,
        address_id=address.id,
        variant=var,
        product_name=prod.name,
        status="confirmed",
        payment_status="captured",
        payment_method="upi",
        total_minor=10000,
        quantity=1,
        order_number="=HYPERLINK(\"http://evil\",\"click\")",
        created_at=datetime(2026, 12, 8, 9, 0, 0, tzinfo=UTC),
    )
    _create_order(
        _f21_db_session,
        user_id=customer.id,
        address_id=address.id,
        variant=var,
        product_name=prod.name,
        status="confirmed",
        payment_status="captured",
        payment_method="upi",
        total_minor=12000,
        quantity=1,
        order_number="+SUM(A1:A2)",
        created_at=datetime(2026, 12, 8, 10, 0, 0, tzinfo=UTC),
    )
    _create_order(
        _f21_db_session,
        user_id=customer.id,
        address_id=address.id,
        variant=var,
        product_name=prod.name,
        status="confirmed",
        payment_status="captured",
        payment_method="upi",
        total_minor=15000,
        quantity=1,
        order_number="@OLD-ORDER",
        created_at=datetime(2026, 10, 1, 10, 0, 0, tzinfo=UTC),
    )

    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield _f21_db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        # Unauthenticated -> 401
        assert client.get("/api/v1/admin/reports/orders.csv").status_code == 401

        # Customer -> 403
        cust_phone = f"+9197{uuid.uuid4().int % 100_000_000:08d}"
        assert (
            client.post(
                "/api/v1/auth/register",
                json={
                    "name": "F21 NonAdmin",
                    "phone": cust_phone,
                    "password": "CustomerPassword123",
                },
            ).status_code
            == 201
        )
        assert client.get("/api/v1/admin/reports/orders.csv").status_code == 403

        # Admin login
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"identifier": owner_phone, "password": owner_password},
            ).status_code
            == 200
        )

        # Date-filtered CSV export (2026-12-08 only -> 2 rows, formula-escaped)
        csv_res = client.get(
            "/api/v1/admin/reports/orders.csv?start_date=2026-12-08&end_date=2026-12-08"
        )
        assert csv_res.status_code == 200
        rows = list(csv.reader(io.StringIO(csv_res.text)))
        assert rows[0] == [
            "id",
            "order_number",
            "status",
            "payment_status",
            "total_minor",
            "currency",
            "created_at",
        ]
        assert len(rows) == 3  # header + 2 orders
        order_numbers = {r[1] for r in rows[1:]}
        assert "'=HYPERLINK(\"http://evil\",\"click\")" in order_numbers
        assert "'+SUM(A1:A2)" in order_numbers

        # all_time=true returns all 3 orders when within limit
        all_res = client.get("/api/v1/admin/reports/orders.csv?all_time=true")
        assert all_res.status_code == 200
        all_rows = list(csv.reader(io.StringIO(all_res.text)))
        assert len(all_rows) == 4
        assert "'@OLD-ORDER" in {r[1] for r in all_rows[1:]}

        # Exceeding max row limit returns 422 validation error (no silent truncation)
        monkeypatch.setattr(reports_service, "MAX_CSV_EXPORT_ROWS", 2)
        over_res = client.get("/api/v1/admin/reports/orders.csv?all_time=true")
        assert over_res.status_code == 422
        assert "exceeds maximum limit" in over_res.json()["error"]["message"]
