"""PostgreSQL persistence, constraint, and ORM metadata tests for S2 catalogue schema."""

import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from sqlalchemy import (
    CheckConstraint,
    Engine,
    ForeignKeyConstraint,
    PrimaryKeyConstraint,
    UniqueConstraint,
    create_engine,
    select,
)
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.base import Base
from app.models import Category, Product, ProductMedia, ProductVariant
from tests.test_migrations import _make_alembic_config, assert_distinct_test_database_target


@pytest.fixture(scope="module")
def pg_engine() -> Generator[Engine, None, None]:
    """Ensure the isolated test database is at Alembic head and yield an engine."""
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping PostgreSQL persistence tests."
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
def db_session(pg_engine: Engine) -> Generator[Session, None, None]:
    """Provide a savepoint-isolated session rolled back cleanly after each test."""
    with pg_engine.connect() as connection:
        outer_tx = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            outer_tx.rollback()


def _create_category(
    session: Session,
    *,
    name: str = "Fresh Vegetables",
    slug: str | None = None,
    parent_id: uuid.UUID | None = None,
    sort_order: int = 0,
    is_active: bool = True,
) -> Category:
    category = Category(
        name=name,
        slug=slug or f"cat-{uuid.uuid4().hex[:8]}",
        parent_id=parent_id,
        sort_order=sort_order,
        is_active=is_active,
    )
    session.add(category)
    session.commit()
    return category


def _create_product(
    session: Session,
    *,
    category_id: uuid.UUID,
    name: str = "Organic Tomatoes",
    slug: str | None = None,
    status: str = "draft",
    is_featured: bool = False,
    description: str = "",
    media_video_url: str | None = None,
) -> Product:
    product = Product(
        category_id=category_id,
        name=name,
        slug=slug or f"prod-{uuid.uuid4().hex[:8]}",
        status=status,
        is_featured=is_featured,
        description=description,
        media_video_url=media_video_url,
    )
    session.add(product)
    session.commit()
    return product


def _create_variant(
    session: Session,
    *,
    product_id: uuid.UUID,
    sku: str | None = None,
    label: str = "500 g Pack",
    unit: str = "500g",
    price_minor: int = 12000,
    currency: str = "INR",
    is_active: bool = True,
    sort_order: int = 0,
) -> ProductVariant:
    variant = ProductVariant(
        product_id=product_id,
        sku=sku if sku is not None else f"SKU-{uuid.uuid4().hex[:8].upper()}",
        label=label,
        unit=unit,
        price_minor=price_minor,
        currency=currency,
        is_active=is_active,
        sort_order=sort_order,
    )
    session.add(variant)
    session.commit()
    return variant


# ---------------------------------------------------------------------------
# 1. ORM Metadata & Scope Verification (Unit)
# ---------------------------------------------------------------------------


def test_orm_metadata_scope_and_no_deferred_columns() -> None:
    catalogue_tables = {"categories", "products", "product_variants", "product_media"}
    assert catalogue_tables.issubset(Base.metadata.tables.keys())
    for deferred_table in (
        "otp_challenges",
        "delivery_zones",
        "delivery_slots",
        "inventory",
        "inventory_reservations",
        "checkout_quotes",
        "checkout_quote_items",
        "orders",
        "payments",
        "wallet",
        "referrals",
        "audit_events",
    ):
        assert deferred_table not in Base.metadata.tables

    products_cols = set(Product.__table__.columns.keys())
    variants_cols = set(ProductVariant.__table__.columns.keys())
    assert "compare_at_price_minor" not in products_cols
    assert "compare_at_price_minor" not in variants_cols
    for deferred_col in ("stock", "stock_qty", "quantity", "inventory_count"):
        assert deferred_col not in products_cols
        assert deferred_col not in variants_cols


def test_orm_naming_conventions_explicit_indexes_and_identifier_lengths() -> None:
    expected_pks = {
        "categories": "pk_categories",
        "products": "pk_products",
        "product_variants": "pk_product_variants",
        "product_media": "pk_product_media",
    }
    expected_fks = {
        "categories": {"fk_categories_parent_id_categories"},
        "products": {"fk_products_category_id_categories"},
        "product_variants": {"fk_product_variants_product_id_products"},
        "product_media": {"fk_product_media_product_id_products"},
    }
    expected_uqs = {
        "categories": {"uq_categories_slug"},
        "products": {"uq_products_slug"},
        "product_variants": {"uq_product_variants_sku", "uq_product_variants_product_id_unit"},
        "product_media": set(),
    }
    expected_cks = {
        "categories": {
            "ck_categories_name_non_empty",
            "ck_categories_slug_non_empty",
            "ck_categories_parent_not_self",
            "ck_categories_sort_order_non_negative",
        },
        "products": {
            "ck_products_name_non_empty",
            "ck_products_slug_non_empty",
            "ck_products_status_valid",
            "ck_products_media_video_url_non_empty",
        },
        "product_variants": {
            "ck_product_variants_sku_non_empty",
            "ck_product_variants_label_non_empty",
            "ck_product_variants_unit_non_empty",
            "ck_product_variants_price_minor_non_negative",
            "ck_product_variants_currency_iso_upper",
            "ck_product_variants_sort_order_non_negative",
        },
        "product_media": {
            "ck_product_media_url_non_empty",
            "ck_product_media_media_type_valid",
            "ck_product_media_sort_order_non_negative",
        },
    }
    expected_indexes = {
        "categories": {"ix_categories_parent_id", "ix_categories_is_active_sort_order_id"},
        "products": {
            "ix_products_category_id_status",
            "ix_products_status_is_featured_created_at_id",
        },
        "product_variants": {
            "ix_product_variants_product_id_is_active_sort_order",
            "ix_product_variants_price_minor",
        },
        "product_media": {
            "uq_product_media_primary_per_product",
            "ix_product_media_product_id_sort_order",
        },
    }

    for table_name in expected_pks:
        table = Base.metadata.tables[table_name]
        pks = [c.name for c in table.constraints if isinstance(c, PrimaryKeyConstraint)]
        fks = {c.name for c in table.constraints if isinstance(c, ForeignKeyConstraint)}
        uqs = {c.name for c in table.constraints if isinstance(c, UniqueConstraint)}
        cks = {c.name for c in table.constraints if isinstance(c, CheckConstraint)}
        ixs = {ix.name for ix in table.indexes}

        assert pks == [expected_pks[table_name]]
        assert fks == expected_fks[table_name]
        assert uqs == expected_uqs[table_name]
        assert cks == expected_cks[table_name]
        assert ixs == expected_indexes[table_name]

        for ck_name in cks:
            assert ck_name is not None
            assert not ck_name.startswith(f"ck_{table_name}_ck_")

        for identifier in [*pks, *fks, *uqs, *cks, *ixs]:
            assert identifier is not None
            assert len(identifier) <= 63

    media_indexes = {ix.name: ix for ix in ProductMedia.__table__.indexes}
    primary_ix = media_indexes["uq_product_media_primary_per_product"]
    assert primary_ix.unique is True
    assert primary_ix.dialect_options["postgresql"].get("where") is not None


# ---------------------------------------------------------------------------
# 2. Categories & Arbitrary Hierarchy
# ---------------------------------------------------------------------------


def test_category_creation_and_multi_level_hierarchy(db_session: Session) -> None:
    root = _create_category(db_session, name="Produce", slug="produce")
    assert root.parent_id is None
    assert root.sort_order == 0
    assert root.is_active is True
    assert root.created_at is not None
    assert root.updated_at is not None

    child_b = _create_category(
        db_session, name="Leafy Greens", slug="leafy-greens", parent_id=root.id, sort_order=2
    )
    child_a = _create_category(
        db_session, name="Roots", slug="roots", parent_id=root.id, sort_order=1
    )
    grandchild = _create_category(
        db_session, name="Spinach", slug="spinach", parent_id=child_b.id, sort_order=0
    )

    db_session.expire_all()
    loaded_root = db_session.get(Category, root.id)
    assert loaded_root is not None
    assert [c.id for c in loaded_root.children] == [child_a.id, child_b.id]

    loaded_grandchild = db_session.get(Category, grandchild.id)
    assert loaded_grandchild is not None
    assert loaded_grandchild.parent is not None
    assert loaded_grandchild.parent.id == child_b.id
    assert loaded_grandchild.parent.parent is not None
    assert loaded_grandchild.parent.parent.id == root.id


def test_category_rejects_self_parenting(db_session: Session) -> None:
    cat_id = uuid.uuid4()
    self_parent = Category(id=cat_id, name="Self", slug="self-parent", parent_id=cat_id)
    db_session.add(self_parent)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


@pytest.mark.parametrize(
    ("name", "slug", "sort_order"),
    [
        ("", "valid-slug", 0),
        ("   ", "valid-slug", 0),
        ("Valid Name", "", 0),
        ("Valid Name", "   ", 0),
        ("Valid Name", "valid-slug", -1),
    ],
)
def test_category_rejects_invalid_fields(
    db_session: Session, name: str, slug: str, sort_order: int
) -> None:
    category = Category(name=name, slug=slug, sort_order=sort_order)
    db_session.add(category)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_category_rejects_duplicate_slug(db_session: Session) -> None:
    _create_category(db_session, name="Dairy", slug="dairy")
    duplicate = Category(name="Dairy Duplicate", slug="dairy")
    db_session.add(duplicate)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_category_on_delete_restrict_blocks_children_and_products(db_session: Session) -> None:
    parent = _create_category(db_session, name="Grains", slug="grains")
    child = _create_category(db_session, name="Millets", slug="millets", parent_id=parent.id)
    _create_product(db_session, category_id=child.id, name="Foxtail Millet", slug="foxtail-millet")

    db_session.delete(parent)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    loaded_child = db_session.get(Category, child.id)
    assert loaded_child is not None
    db_session.delete(loaded_child)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


# ---------------------------------------------------------------------------
# 3. Products, Unique Slug, Status & Public Visibility
# ---------------------------------------------------------------------------


def test_product_defaults_and_constraints(db_session: Session) -> None:
    category = _create_category(db_session, name="Fruits", slug="fruits")
    product = _create_product(db_session, category_id=category.id, name="Mango", slug="mango")

    assert product.status == "draft"
    assert product.is_featured is False
    assert product.description == ""
    assert product.media_video_url is None

    for valid_status in ("active", "archived", "draft"):
        product.status = valid_status
        db_session.commit()

    duplicate_slug = Product(category_id=category.id, name="Other Mango", slug="mango")
    db_session.add(duplicate_slug)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    for bad_kwargs in (
        {"name": "", "slug": "bad-name-1"},
        {"name": "   ", "slug": "bad-name-2"},
        {"name": "Good", "slug": ""},
        {"name": "Good", "slug": "   "},
        {"name": "Good", "slug": "bad-video-1", "media_video_url": ""},
        {"name": "Good", "slug": "bad-video-2", "media_video_url": "   "},
        {"name": "Good", "slug": "bad-status-1", "status": "published"},
        {"name": "Good", "slug": "bad-status-2", "status": "deleted"},
    ):
        db_session.add(Product(category_id=category.id, **bad_kwargs))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_public_published_product_visibility_query(db_session: Session) -> None:
    active_cat = _create_category(db_session, name="Active Cat", slug="active-cat", is_active=True)
    inactive_cat = _create_category(
        db_session, name="Inactive Cat", slug="inactive-cat", is_active=False
    )

    published_prod = _create_product(
        db_session, category_id=active_cat.id, name="Published", slug="published", status="active"
    )
    _create_variant(
        db_session, product_id=published_prod.id, sku="PUB-500G", unit="500g", is_active=True
    )

    inactive_variant_prod = _create_product(
        db_session,
        category_id=active_cat.id,
        name="Inactive Variant Only",
        slug="inactive-variant-only",
        status="active",
    )
    _create_variant(
        db_session,
        product_id=inactive_variant_prod.id,
        sku="INACT-500G",
        unit="500g",
        is_active=False,
    )

    _create_product(
        db_session,
        category_id=active_cat.id,
        name="No Variants",
        slug="no-variants",
        status="active",
    )

    draft_prod = _create_product(
        db_session, category_id=active_cat.id, name="Draft", slug="draft-prod", status="draft"
    )
    _create_variant(db_session, product_id=draft_prod.id, sku="DRF-500G", unit="500g")

    archived_prod = _create_product(
        db_session,
        category_id=active_cat.id,
        name="Archived",
        slug="archived-prod",
        status="archived",
    )
    _create_variant(db_session, product_id=archived_prod.id, sku="ARC-500G", unit="500g")

    hidden_cat_prod = _create_product(
        db_session,
        category_id=inactive_cat.id,
        name="Hidden Cat Prod",
        slug="hidden-cat-prod",
        status="active",
    )
    _create_variant(db_session, product_id=hidden_cat_prod.id, sku="HID-500G", unit="500g")

    stmt = (
        select(Product.id)
        .join(Product.category)
        .where(
            Category.is_active.is_(True),
            Product.status == "active",
            Product.variants.any(ProductVariant.is_active.is_(True)),
        )
    )
    visible_ids = db_session.scalars(stmt).all()
    assert visible_ids == [published_prod.id]


# ---------------------------------------------------------------------------
# 4. Product Variants, SKU, Price & Currency
# ---------------------------------------------------------------------------


def test_product_variant_sku_and_unit_constraints(db_session: Session) -> None:
    cat = _create_category(db_session, name="Spices", slug="spices")
    prod_a = _create_product(db_session, category_id=cat.id, name="Turmeric", slug="turmeric")
    prod_b = _create_product(db_session, category_id=cat.id, name="Pepper", slug="pepper")

    _create_variant(db_session, product_id=prod_a.id, sku="TUR-250G", unit="250g")
    # Identical unit on a different product is permitted.
    _create_variant(db_session, product_id=prod_b.id, sku="PEP-250G", unit="250g")

    # NULL sku rejected (NOT NULL).
    db_session.add(
        ProductVariant(
            product_id=prod_a.id,
            sku=None,  # type: ignore[arg-type]
            label="500 g",
            unit="500g",
            price_minor=5000,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Empty / whitespace sku rejected.
    for bad_sku in ("", "   "):
        db_session.add(
            ProductVariant(
                product_id=prod_a.id, sku=bad_sku, label="500 g", unit="500g", price_minor=5000
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    # Duplicate sku rejected across different products.
    db_session.add(
        ProductVariant(
            product_id=prod_b.id, sku="TUR-250G", label="500 g", unit="500g", price_minor=5000
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Duplicate (product_id, unit) rejected.
    db_session.add(
        ProductVariant(
            product_id=prod_a.id,
            sku="TUR-250G-ALT",
            label="250 g Alt",
            unit="250g",
            price_minor=5000,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Empty/whitespace label or unit rejected.
    for bad_label, bad_unit in (("", "1kg"), ("   ", "1kg"), ("1 kg", ""), ("1 kg", "   ")):
        db_session.add(
            ProductVariant(
                product_id=prod_a.id,
                sku=f"SKU-{uuid.uuid4().hex[:6]}",
                label=bad_label,
                unit=bad_unit,
                price_minor=5000,
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_product_variant_price_currency_and_sort_order_constraints(db_session: Session) -> None:
    cat = _create_category(db_session, name="Oils", slug="oils")
    product = _create_product(db_session, category_id=cat.id, name="Ghee", slug="ghee")

    free_sample = _create_variant(
        db_session, product_id=product.id, sku="GHEE-FREE", unit="50ml", price_minor=0
    )
    assert free_sample.price_minor == 0
    assert free_sample.currency == "INR"
    assert free_sample.is_active is True
    assert free_sample.sort_order == 0

    usd_variant = _create_variant(
        db_session,
        product_id=product.id,
        sku="GHEE-USD",
        unit="500ml",
        price_minor=1500,
        currency="USD",
    )
    assert usd_variant.currency == "USD"

    # Negative price_minor rejected.
    db_session.add(
        ProductVariant(
            product_id=product.id, sku="GHEE-NEG", label="Bad", unit="100ml", price_minor=-1
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Invalid currency rejected by check constraint (or VARCHAR(3) length limit).
    for bad_currency in ("inr", "IN", "123", "I R"):
        db_session.add(
            ProductVariant(
                product_id=product.id,
                sku=f"GHEE-{uuid.uuid4().hex[:6]}",
                label="Bad Curr",
                unit=f"u-{uuid.uuid4().hex[:4]}",
                price_minor=100,
                currency=bad_currency,
            )
        )
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    db_session.add(
        ProductVariant(
            product_id=product.id,
            sku=f"GHEE-{uuid.uuid4().hex[:6]}",
            label="Bad Curr",
            unit=f"u-{uuid.uuid4().hex[:4]}",
            price_minor=100,
            currency="INRR",
        )
    )
    with pytest.raises(DataError):
        db_session.commit()
    db_session.rollback()

    # Negative sort_order rejected.
    db_session.add(
        ProductVariant(
            product_id=product.id,
            sku="GHEE-SORT",
            label="Bad Sort",
            unit="1l",
            price_minor=100,
            sort_order=-1,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_product_on_delete_restrict_blocks_deleting_product_with_variants(
    db_session: Session,
) -> None:
    cat = _create_category(db_session, name="Honey", slug="honey")
    product = _create_product(db_session, category_id=cat.id, name="Forest Honey", slug="honey-1")
    _create_variant(db_session, product_id=product.id, sku="HON-500G", unit="500g")

    db_session.delete(product)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


# ---------------------------------------------------------------------------
# 5. Product Media Primary Uniqueness, Deterministic Ordering & Cascade Delete
# ---------------------------------------------------------------------------


def test_product_media_primary_uniqueness_across_and_within_products(db_session: Session) -> None:
    cat = _create_category(db_session, name="Pulses", slug="pulses")
    prod_a = _create_product(db_session, category_id=cat.id, name="Toor Dal", slug="toor-dal")
    prod_b = _create_product(db_session, category_id=cat.id, name="Moong Dal", slug="moong-dal")

    db_session.add_all(
        [
            ProductMedia(
                product_id=prod_a.id, url="https://cdn.example/a-main.jpg", is_primary=True
            ),
            ProductMedia(
                product_id=prod_a.id, url="https://cdn.example/a-alt1.jpg", is_primary=False
            ),
            ProductMedia(
                product_id=prod_a.id, url="https://cdn.example/a-alt2.jpg", is_primary=False
            ),
            ProductMedia(
                product_id=prod_b.id, url="https://cdn.example/b-main.jpg", is_primary=True
            ),
        ]
    )
    db_session.commit()

    db_session.add(
        ProductMedia(product_id=prod_a.id, url="https://cdn.example/a-second.jpg", is_primary=True)
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_product_media_deterministic_ordering(db_session: Session) -> None:
    cat = _create_category(db_session, name="Tea", slug="tea")
    product = _create_product(db_session, category_id=cat.id, name="Assam Tea", slug="assam-tea")

    t0 = datetime(2026, 12, 1, 10, 0, 0, tzinfo=UTC)
    t1 = t0 + timedelta(seconds=10)
    t2 = t0 + timedelta(seconds=20)
    low_id, high_id = sorted([uuid.uuid4(), uuid.uuid4()])

    m_sort5 = ProductMedia(
        product_id=product.id,
        url="https://cdn.example/sort5.jpg",
        is_primary=False,
        sort_order=5,
        created_at=t0,
    )
    m_tie_later_time = ProductMedia(
        product_id=product.id,
        url="https://cdn.example/tie-t2.jpg",
        is_primary=False,
        sort_order=2,
        created_at=t2,
    )
    m_tie_high_id = ProductMedia(
        id=high_id,
        product_id=product.id,
        url="https://cdn.example/tie-high-id.jpg",
        is_primary=False,
        sort_order=2,
        created_at=t1,
    )
    m_tie_low_id = ProductMedia(
        id=low_id,
        product_id=product.id,
        url="https://cdn.example/tie-low-id.jpg",
        is_primary=False,
        sort_order=2,
        created_at=t1,
    )
    m_sort0 = ProductMedia(
        product_id=product.id,
        url="https://cdn.example/sort0.jpg",
        is_primary=False,
        sort_order=0,
        created_at=t2,
    )
    m_primary_high_sort = ProductMedia(
        product_id=product.id,
        url="https://cdn.example/primary.jpg",
        is_primary=True,
        sort_order=99,
        created_at=t2,
    )

    db_session.add_all(
        [m_sort5, m_tie_later_time, m_tie_high_id, m_tie_low_id, m_sort0, m_primary_high_sort]
    )
    db_session.commit()

    expected_order = [
        m_primary_high_sort.id,
        m_sort0.id,
        m_tie_low_id.id,
        m_tie_high_id.id,
        m_tie_later_time.id,
        m_sort5.id,
    ]

    db_session.expire(product, ["media"])
    assert [m.id for m in product.media] == expected_order

    explicit_ids = db_session.scalars(
        select(ProductMedia.id)
        .where(ProductMedia.product_id == product.id)
        .order_by(
            ProductMedia.is_primary.desc(),
            ProductMedia.sort_order.asc(),
            ProductMedia.created_at.asc(),
            ProductMedia.id.asc(),
        )
    ).all()
    assert explicit_ids == expected_order


def test_product_media_check_constraints_and_defaults(db_session: Session) -> None:
    cat = _create_category(db_session, name="Coffee", slug="coffee")
    product = _create_product(db_session, category_id=cat.id, name="Arabica", slug="arabica")

    img = ProductMedia(product_id=product.id, url="https://cdn.example/coffee.jpg")
    vid = ProductMedia(
        product_id=product.id,
        url="https://cdn.example/coffee.mp4",
        media_type="video",
        alt_text="Brewing video",
        sort_order=1,
    )
    db_session.add_all([img, vid])
    db_session.commit()

    assert img.alt_text == ""
    assert img.media_type == "image"
    assert img.is_primary is False
    assert img.sort_order == 0

    for bad_kwargs in (
        {"url": ""},
        {"url": "   "},
        {"url": "https://cdn.example/bad.mp3", "media_type": "audio"},
        {"url": "https://cdn.example/bad.jpg", "sort_order": -1},
    ):
        db_session.add(ProductMedia(product_id=product.id, **bad_kwargs))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_product_on_delete_cascade_removes_product_media(db_session: Session) -> None:
    cat = _create_category(db_session, name="Nuts", slug="nuts")
    product = _create_product(db_session, category_id=cat.id, name="Almonds", slug="almonds")
    db_session.add_all(
        [
            ProductMedia(
                product_id=product.id, url="https://cdn.example/alm1.jpg", is_primary=True
            ),
            ProductMedia(
                product_id=product.id, url="https://cdn.example/alm2.jpg", is_primary=False
            ),
        ]
    )
    db_session.commit()

    db_session.delete(product)
    db_session.commit()
    db_session.expire_all()

    remaining_media = db_session.scalars(
        select(ProductMedia.id).where(ProductMedia.product_id == product.id)
    ).all()
    assert remaining_media == []


@pytest.mark.parametrize("whitespace", ["   \t\n", "\t", "\n"])
def test_non_empty_constraints_reject_tab_and_newline_whitespace(
    db_session: Session, whitespace: str
) -> None:
    """Whitespace-only values beyond ASCII space must fail all *_non_empty CHECK constraints."""
    cat = _create_category(db_session, name="Valid Cat", slug="valid-cat-ws")
    prod = _create_product(
        db_session, category_id=cat.id, name="Valid Prod", slug="valid-prod-ws"
    )

    bad_records = [
        Category(name=whitespace, slug=f"ws-cat-{uuid.uuid4().hex[:6]}"),
        Category(name="Valid", slug=whitespace),
        Product(category_id=cat.id, name=whitespace, slug=f"ws-prod-{uuid.uuid4().hex[:6]}"),
        Product(category_id=cat.id, name="Valid", slug=whitespace),
        Product(
            category_id=cat.id,
            name="Valid",
            slug=f"ws-vid-{uuid.uuid4().hex[:6]}",
            media_video_url=whitespace,
        ),
        ProductVariant(
            product_id=prod.id,
            sku=whitespace,
            label="Valid",
            unit=f"u-{uuid.uuid4().hex[:6]}",
            price_minor=100,
        ),
        ProductVariant(
            product_id=prod.id,
            sku=f"SKU-{uuid.uuid4().hex[:6]}",
            label=whitespace,
            unit=f"u-{uuid.uuid4().hex[:6]}",
            price_minor=100,
        ),
        ProductVariant(
            product_id=prod.id,
            sku=f"SKU-{uuid.uuid4().hex[:6]}",
            label="Valid",
            unit=whitespace,
            price_minor=100,
        ),
        ProductMedia(product_id=prod.id, url=whitespace),
    ]

    for record in bad_records:
        db_session.add(record)
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()
