"""Live PostgreSQL HTTP and concurrency tests for F10 saved addresses."""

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
from app.models.cart import Cart, CartItem
from app.models.category import Category
from app.models.checkout_quote import CheckoutQuote
from app.models.inventory import InventoryBalance
from app.models.product import Product
from app.models.product_variant import ProductVariant
from app.models.user import User
from app.schemas.address import CreateAddressPayload
from app.services import profile as profile_service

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
def clean_address_db(pg_engine: Engine) -> Generator[None, None, None]:
    def _truncate() -> None:
        with Session(pg_engine) as session:
            session.execute(delete(CheckoutQuote))
            session.execute(delete(CartItem))
            session.execute(delete(Cart))
            session.execute(delete(Address))
            session.execute(delete(InventoryBalance))
            session.execute(delete(ProductVariant))
            session.execute(delete(Product))
            session.execute(delete(Category))
            session.execute(delete(User))
            session.commit()

    _truncate()
    yield
    _truncate()


def _create_user(session: Session, *, phone: str, email: str) -> User:
    user = User(
        name="Address Tester",
        phone=phone,
        email=email,
        password_hash=hash_password("strongpassword123"),
        role="customer",
        status="active",
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def _make_client(pg_engine: Engine) -> TestClient:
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
    return TestClient(app)


def test_live_address_crud_ownership_quoted_delete_and_default_fallback(
    pg_engine: Engine,
    clean_address_db: None,
) -> None:
    with Session(pg_engine) as session:
        user_a = _create_user(session, phone="9800000001", email="addr_a@example.com")
        cat = Category(name="Greens", slug="greens", is_active=True)
        session.add(cat)
        session.flush()
        prod = Product(category_id=cat.id, name="Spinach", slug="spinach", status="active")
        session.add(prod)
        session.flush()
        var = ProductVariant(
            product_id=prod.id,
            sku="SKU-SPIN-1",
            label="500 g",
            unit="500 g",
            price_minor=4500,
            currency="INR",
            is_active=True,
        )
        session.add(var)
        session.flush()
        session.add(InventoryBalance(variant_id=var.id, on_hand=10, reserved=0))
        session.commit()
        variant_id = str(var.id)
        user_a_id = user_a.id

    with _make_client(pg_engine) as client_a, _make_client(pg_engine) as client_b:
        # Register/login both users
        assert (
            client_a.post(
                "/api/v1/auth/login",
                headers=CSRF_HEADERS,
                json={"identifier": "9800000001", "password": "strongpassword123"},
            ).status_code
            == 200
        )
        assert (
            client_b.post(
                "/api/v1/auth/register",
                headers=CSRF_HEADERS,
                json={
                    "name": "User B",
                    "phone": "9800000002",
                    "email": "addr_b@example.com",
                    "password": "strongpassword123",
                },
            ).status_code
            == 201
        )

        from app.models.serviceability import ServiceablePincode

        with Session(pg_engine) as session:
            for pin in ("411001", "411038"):
                if (
                    session.scalar(
                        select(ServiceablePincode).where(ServiceablePincode.pincode == pin)
                    )
                    is None
                ):
                    session.add(
                        ServiceablePincode(
                            pincode=pin,
                            city="Pune",
                            state="Maharashtra",
                            is_active=True,
                            min_order_minor=0,
                            delivery_fee_minor=0,
                        )
                    )
            session.commit()

        # Whitespace validation -> 422
        bad = client_a.post(
            "/api/v1/addresses",
            headers=CSRF_HEADERS,
            json={
                "recipient_name": "   ",
                "phone": "9800000001",
                "line1": "12 MG Road",
                "locality": "Camp",
                "city": "Pune",
                "pincode": "411001",
            },
        )
        assert bad.status_code == 422
        assert bad.json()["error"]["code"] == "validation_error"

        # Create address 1 (default) and address 2 (switches default)
        a1 = client_a.post(
            "/api/v1/addresses",
            headers=CSRF_HEADERS,
            json={
                "recipient_name": "Asha One",
                "phone": "9800000001",
                "line1": "10 First St",
                "locality": "Camp",
                "city": "Pune",
                "pincode": "411001",
                "is_default": True,
            },
        )
        assert a1.status_code == 201
        a1_id = a1.json()["id"]

        a2 = client_a.post(
            "/api/v1/addresses",
            headers=CSRF_HEADERS,
            json={
                "recipient_name": "Asha Two",
                "phone": "9800000001",
                "line1": "20 Second St",
                "locality": "Kothrud",
                "city": "Pune",
                "pincode": "411038",
                "is_default": True,
            },
        )
        assert a2.status_code == 201
        a2_id = a2.json()["id"]

        listed = client_a.get("/api/v1/addresses").json()
        assert [x["id"] for x in listed] == [a2_id, a1_id]
        assert listed[0]["is_default"] is True
        assert listed[1]["is_default"] is False

        # Ownership isolation: User B gets 404 on User A's address
        assert (
            client_b.patch(
                f"/api/v1/addresses/{a2_id}",
                headers=CSRF_HEADERS,
                json={"city": "Mumbai"},
            ).status_code
            == 404
        )
        assert (
            client_b.delete(
                f"/api/v1/addresses/{a2_id}",
                headers=CSRF_HEADERS,
            ).status_code
            == 404
        )
        assert (
            client_a.delete("/api/v1/addresses/not-a-uuid", headers=CSRF_HEADERS).status_code == 404
        )

        # Create a CheckoutQuote referencing a2_id, then delete a2_id
        assert (
            client_a.put(
                f"/api/v1/cart/items/{variant_id}",
                headers=CSRF_HEADERS,
                json={"quantity": 1},
            ).status_code
            == 200
        )
        quote_res = client_a.post(
            "/api/v1/checkout/quote",
            headers=CSRF_HEADERS,
            json={"address_id": a2_id},
        )
        assert quote_res.status_code == 200

        del_res = client_a.delete(f"/api/v1/addresses/{a2_id}", headers=CSRF_HEADERS)
        assert del_res.status_code == 204

        # Deterministic fallback: remaining address a1_id is promoted to default
        after_del = client_a.get("/api/v1/addresses").json()
        assert len(after_del) == 1
        assert after_del[0]["id"] == a1_id
        assert after_del[0]["is_default"] is True

        # Confirm quote was cleaned up
        with Session(pg_engine) as session:
            quotes = session.scalars(
                select(CheckoutQuote).where(CheckoutQuote.user_id == user_a_id)
            ).all()
            assert quotes == []


def test_concurrent_default_address_creation_is_race_safe(
    pg_engine: Engine,
    clean_address_db: None,
) -> None:
    from app.models.serviceability import ServiceablePincode

    with Session(pg_engine) as session:
        for pin in ("411001", "411038"):
            if (
                session.scalar(
                    select(ServiceablePincode).where(ServiceablePincode.pincode == pin)
                )
                is None
            ):
                session.add(
                    ServiceablePincode(
                        pincode=pin,
                        city="Pune",
                        state="Maharashtra",
                        is_active=True,
                        min_order_minor=0,
                        delivery_fee_minor=0,
                    )
                )
        user = _create_user(session, phone="9800000099", email="addr_conc@example.com")
        user_id = user.id

    def _worker(idx: int) -> str:
        with Session(pg_engine) as session:
            u = session.get(User, user_id)
            assert u is not None
            dto = profile_service.create_address(
                session,
                u,
                CreateAddressPayload(
                    recipient_name=f"User {idx}",
                    phone="9800000099",
                    line1=f"{idx} Concurrency Rd",
                    locality="Area",
                    city="Pune",
                    pincode="411001",
                    is_default=True,
                ),
            )
            return dto.id

    with ThreadPoolExecutor(max_workers=6) as pool:
        created_ids = list(pool.map(_worker, range(6)))

    assert len(created_ids) == 6
    with Session(pg_engine) as session:
        rows = session.scalars(select(Address).where(Address.user_id == user_id)).all()
        assert len(rows) == 6
        defaults = [r for r in rows if r.is_default]
        assert len(defaults) == 1
