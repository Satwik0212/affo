"""Live PostgreSQL HTTP and concurrency tests for F11 persistent shopping cart."""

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
from app.models.cart import Cart, CartItem
from app.models.category import Category
from app.models.inventory import InventoryBalance
from app.models.product import Product
from app.models.product_media import ProductMedia
from app.models.product_variant import ProductVariant
from app.models.user import User
from app.services import cart as cart_service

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
def clean_cart_db(pg_engine: Engine) -> Generator[None, None, None]:
    def _truncate() -> None:
        with Session(pg_engine) as session:
            session.execute(delete(CartItem))
            session.execute(delete(Cart))
            session.execute(delete(InventoryBalance))
            session.execute(delete(ProductMedia))
            session.execute(delete(ProductVariant))
            session.execute(delete(Product))
            session.execute(delete(Category))
            session.execute(delete(User))
            session.commit()

    _truncate()
    yield
    _truncate()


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


def test_live_cart_metadata_quantity_semantics_and_stale_availability(
    pg_engine: Engine,
    clean_cart_db: None,
) -> None:
    with Session(pg_engine) as session:
        user = User(
            name="Cart Tester",
            phone="9800011111",
            email="cart_f11@example.com",
            password_hash=hash_password("strongpassword123"),
            role="customer",
            status="active",
        )
        cat = Category(name="Fruits", slug="fruits", is_active=True)
        session.add_all([user, cat])
        session.flush()

        prod = Product(
            category_id=cat.id,
            name="Shimla Apple",
            slug="shimla-apple",
            status="active",
        )
        session.add(prod)
        session.flush()

        session.add(
            ProductMedia(
                product_id=prod.id,
                url="/images/products/apple.jpg",
                alt_text="Shimla Apple",
                media_type="image",
                is_primary=True,
                sort_order=0,
            )
        )
        var = ProductVariant(
            product_id=prod.id,
            sku="SKU-APPL-1KG",
            label="1 kg pack",
            unit="1 kg",
            price_minor=14000,
            currency="INR",
            is_active=True,
        )
        session.add(var)
        session.flush()
        session.add(InventoryBalance(variant_id=var.id, on_hand=3, reserved=0))
        session.commit()
        product_id = str(prod.id)
        variant_id = str(var.id)
        var_uuid = var.id
        prod_uuid = prod.id

    with _make_client(pg_engine) as client:
        assert (
            client.post(
                "/api/v1/auth/login",
                headers=CSRF_HEADERS,
                json={"identifier": "9800011111", "password": "strongpassword123"},
            ).status_code
            == 200
        )

        # Empty cart
        empty = client.get("/api/v1/cart")
        assert empty.status_code == 200
        assert empty.json() == {"items": []}

        # Quantity bounds: 0 and 100 rejected with 422
        assert (
            client.put(
                f"/api/v1/cart/items/{variant_id}",
                headers=CSRF_HEADERS,
                json={"quantity": 0},
            ).status_code
            == 422
        )
        assert (
            client.put(
                f"/api/v1/cart/items/{variant_id}",
                headers=CSRF_HEADERS,
                json={"quantity": 100},
            ).status_code
            == 422
        )

        # Exact set-quantity semantics (2, then set to 3, not 5)
        r1 = client.put(
            f"/api/v1/cart/items/{variant_id}",
            headers=CSRF_HEADERS,
            json={"quantity": 2},
        )
        assert r1.status_code == 200
        line = r1.json()["items"][0]
        assert line["quantity"] == 2
        assert line["display_price"] == {"amount_minor": 14000, "currency": "INR"}
        assert line["product_id"] == product_id
        assert line["product_name"] == "Shimla Apple"
        assert line["product_slug"] == "shimla-apple"
        assert line["variant_label"] == "1 kg pack"
        assert line["unit"] == "1 kg"
        assert line["image_url"] == "/images/products/apple.jpg"
        assert line["available"] is True
        assert line["unavailable_reason"] is None

        # Set to 5 (exceeds on_hand=3) -> cart reflects insufficient stock as stale/unavailable
        r2 = client.put(
            f"/api/v1/cart/items/{variant_id}",
            headers=CSRF_HEADERS,
            json={"quantity": 5},
        )
        assert r2.status_code == 200
        stale_line = r2.json()["items"][0]
        assert stale_line["quantity"] == 5
        assert stale_line["available"] is False
        assert stale_line["unavailable_reason"] == "Only 3 units available."

        # Deactivate variant in DB -> GET /cart surfaces stale reason
        with Session(pg_engine) as session:
            v = session.get(ProductVariant, var_uuid)
            assert v is not None
            v.is_active = False
            session.commit()

        after_deact = client.get("/api/v1/cart").json()["items"][0]
        assert after_deact["available"] is False
        assert after_deact["unavailable_reason"] == "Variant is no longer available."

        # Reactivate variant but archive product -> GET /cart surfaces inactive product
        with Session(pg_engine) as session:
            v = session.get(ProductVariant, var_uuid)
            p = session.get(Product, prod_uuid)
            assert v is not None and p is not None
            v.is_active = True
            p.status = "archived"
            session.commit()

        after_arch = client.get("/api/v1/cart").json()["items"][0]
        assert after_arch["available"] is False
        assert after_arch["unavailable_reason"] == "Product is no longer active."

        # Delete is idempotent (204 both times)
        assert (
            client.delete(f"/api/v1/cart/items/{variant_id}", headers=CSRF_HEADERS).status_code
            == 204
        )
        assert (
            client.delete(f"/api/v1/cart/items/{variant_id}", headers=CSRF_HEADERS).status_code
            == 204
        )
        assert client.get("/api/v1/cart").json() == {"items": []}


def test_concurrent_cart_creation_and_upsert_is_race_safe(
    pg_engine: Engine,
    clean_cart_db: None,
) -> None:
    with Session(pg_engine) as session:
        user = User(
            name="Concurrent Cart User",
            phone="9800022222",
            email="cart_conc@example.com",
            password_hash=hash_password("strongpassword123"),
            role="customer",
            status="active",
        )
        cat = Category(name="Veg", slug="veg", is_active=True)
        session.add_all([user, cat])
        session.flush()
        prod = Product(category_id=cat.id, name="Tomato", slug="tomato", status="active")
        session.add(prod)
        session.flush()
        variants = []
        for idx in range(6):
            v = ProductVariant(
                product_id=prod.id,
                sku=f"SKU-TOM-{idx}",
                label=f"{idx + 1}00 g",
                unit=f"{idx + 1}00 g",
                price_minor=4000,
                currency="INR",
                is_active=True,
            )
            session.add(v)
            session.flush()
            session.add(InventoryBalance(variant_id=v.id, on_hand=20, reserved=0))
            variants.append(str(v.id))
        session.commit()
        user_id = user.id

    def _worker(vid: str) -> int:
        with Session(pg_engine) as session:
            u = session.get(User, user_id)
            assert u is not None
            res = cart_service.upsert_cart_item(session, u, vid, 2)
            return len(res.items)

    with ThreadPoolExecutor(max_workers=6) as pool:
        counts = list(pool.map(_worker, variants))

    assert len(counts) == 6
    with Session(pg_engine) as session:
        carts = session.scalars(select(Cart).where(Cart.user_id == user_id)).all()
        assert len(carts) == 1
        items = session.scalars(select(CartItem).where(CartItem.cart_id == carts[0].id)).all()
        assert len(items) == 6


def test_put_cart_item_returns_fresh_items_with_expire_on_commit_false(
    pg_engine: Engine,
    clean_cart_db: None,
) -> None:
    """Regression test matching production sessionmaker(expire_on_commit=False)."""
    with Session(pg_engine) as session:
        user = User(
            name="Fresh Cart User",
            phone="9800033333",
            email="cart_fresh@example.com",
            password_hash=hash_password("strongpassword123"),
            role="customer",
            status="active",
        )
        cat = Category(name="Fruits", slug="fruits-fresh", is_active=True)
        session.add_all([user, cat])
        session.flush()
        prod = Product(category_id=cat.id, name="Mango", slug="mango-fresh", status="active")
        session.add(prod)
        session.flush()
        variant = ProductVariant(
            product_id=prod.id,
            sku="SKU-MAN-1",
            label="1 kg",
            unit="1 kg",
            price_minor=12000,
            currency="INR",
            is_active=True,
        )
        session.add(variant)
        session.flush()
        session.add(InventoryBalance(variant_id=variant.id, on_hand=10, reserved=0))
        session.commit()
        user_id = user.id
        variant_id = str(variant.id)

    with Session(pg_engine, expire_on_commit=False) as session:
        u = session.get(User, user_id)
        assert u is not None
        first = cart_service.upsert_cart_item(session, u, variant_id, 1)
        assert len(first.items) == 1
        assert first.items[0].variant_id == variant_id
        assert first.items[0].quantity == 1

        updated = cart_service.upsert_cart_item(session, u, variant_id, 3)
        assert len(updated.items) == 1
        assert updated.items[0].quantity == 3
