"""Alembic configuration, target-separation safety, and S2 migration lifecycle tests."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine.url import make_url

from app.core.config import Settings, get_settings

BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"
CATALOGUE_TABLES = {"categories", "products", "product_variants", "product_media"}


def _normalize_target(raw_url: str) -> tuple[str, int, str]:
    """Extract normalized (host, port, database) without exposing credentials."""
    parsed = make_url(raw_url)
    host = (parsed.host or "localhost").lower()
    port = parsed.port or 5432
    database = (parsed.database or "").lstrip("/")
    return (host, port, database)


def assert_distinct_test_database_target(test_url: str, runtime_url: str | None) -> None:
    """Fail if TEST_DATABASE_URL points to the same target as DATABASE_URL."""
    if not runtime_url:
        return
    if _normalize_target(test_url) == _normalize_target(runtime_url):
        raise RuntimeError(
            "Safety error: TEST_DATABASE_URL targets the same host, port, and database "
            "as DATABASE_URL. Configure a dedicated isolated test database."
        )


def _make_alembic_config(db_url: str | None = None) -> Config:
    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    if db_url:
        # Pass via attributes to avoid configparser '%' interpolation on encoded credentials.
        cfg.attributes["database_url"] = db_url
    return cfg


def test_alembic_has_single_catalogue_head() -> None:
    cfg = _make_alembic_config()
    script = ScriptDirectory.from_config(cfg)
    assert script.get_heads() == ["0002_catalogue_schema"]

    head_revision = script.get_revision("0002_catalogue_schema")
    assert head_revision is not None
    assert head_revision.down_revision == "0001_baseline"

    baseline_revision = script.get_revision("0001_baseline")
    assert baseline_revision is not None
    assert baseline_revision.down_revision is None


def test_settings_loads_test_database_url_from_dotenv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        "TEST_DATABASE_URL="
        "postgresql+psycopg://postgres:placeholder@localhost:5432/annapurna_test\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=dotenv)
    assert settings.test_database_url is not None
    assert _normalize_target(settings.test_database_url) == ("localhost", 5432, "annapurna_test")


def test_alembic_config_handles_percent_encoded_credentials() -> None:
    synthetic_url = "postgresql+psycopg://user:p%40ss%25word@localhost:5432/annapurna_test"
    cfg = _make_alembic_config(db_url=synthetic_url)
    assert cfg.attributes["database_url"] == synthetic_url
    parsed = make_url(cfg.attributes["database_url"])
    assert parsed.password == "p@ss%word"


def test_runtime_and_test_database_targets_must_be_distinct() -> None:
    runtime_url = "postgresql+psycopg://app_user:secret1@LocalHost/annapurna_dev?sslmode=disable"
    matching_test = "postgresql+psycopg://test_user:secret2@localhost:5432/annapurna_dev"
    distinct_test = "postgresql+psycopg://test_user:secret2@localhost:5432/annapurna_test"

    with pytest.raises(RuntimeError, match="same host, port, and database"):
        assert_distinct_test_database_target(matching_test, runtime_url)

    assert_distinct_test_database_target(distinct_test, runtime_url)


def test_alembic_upgrade_downgrade_and_schema_on_isolated_test_db() -> None:
    get_settings.cache_clear()
    settings = get_settings()
    test_db_url = settings.test_database_url
    if not test_db_url:
        pytest.skip(
            "TEST_DATABASE_URL is not configured; skipping isolated PostgreSQL migration test."
        )

    assert_distinct_test_database_target(test_db_url, settings.database_url)

    cfg = _make_alembic_config(db_url=test_db_url)
    engine = create_engine(test_db_url)
    try:
        with engine.connect() as conn:
            current_rev = MigrationContext.configure(conn).get_current_revision()

        if current_rev is None:
            command.upgrade(cfg, "0001_baseline")
        elif current_rev != "0001_baseline":
            command.downgrade(cfg, "0001_baseline")

        try:
            with engine.connect() as conn:
                baseline_version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
            assert baseline_version == "0001_baseline"
            assert CATALOGUE_TABLES.isdisjoint(set(inspect(engine).get_table_names()))

            command.upgrade(cfg, "0002_catalogue_schema")

            with engine.connect() as conn:
                upgraded_version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
            assert upgraded_version == "0002_catalogue_schema"

            inspector = inspect(engine)
            table_names = set(inspector.get_table_names())
            assert CATALOGUE_TABLES.issubset(table_names)

            expected_columns = {
                "categories": {
                    "id",
                    "name",
                    "slug",
                    "parent_id",
                    "sort_order",
                    "is_active",
                    "created_at",
                    "updated_at",
                },
                "products": {
                    "id",
                    "category_id",
                    "name",
                    "slug",
                    "description",
                    "status",
                    "is_featured",
                    "media_video_url",
                    "created_at",
                    "updated_at",
                },
                "product_variants": {
                    "id",
                    "product_id",
                    "sku",
                    "label",
                    "unit",
                    "price_minor",
                    "currency",
                    "is_active",
                    "sort_order",
                    "created_at",
                    "updated_at",
                },
                "product_media": {
                    "id",
                    "product_id",
                    "url",
                    "alt_text",
                    "media_type",
                    "is_primary",
                    "sort_order",
                    "created_at",
                },
            }
            for table_name, cols in expected_columns.items():
                actual_cols = {col["name"] for col in inspector.get_columns(table_name)}
                assert actual_cols == cols

            with engine.connect() as conn:
                constraint_rows = conn.execute(
                    text(
                        """
                        SELECT c.relname AS table_name,
                               con.conname AS constraint_name,
                               con.contype AS constraint_type,
                               con.confdeltype AS fk_delete_action
                        FROM pg_constraint con
                        JOIN pg_class c ON c.oid = con.conrelid
                        JOIN pg_namespace n ON n.oid = c.relnamespace
                        WHERE n.nspname = current_schema()
                          AND c.relname = ANY(:tables)
                          AND con.contype IN ('p', 'u', 'f', 'c')
                        """
                    ),
                    {"tables": sorted(CATALOGUE_TABLES)},
                ).mappings()
                constraints_by_table: dict[str, dict[str, tuple[str, str | None]]] = {}
                for row in constraint_rows:
                    ctype = row["constraint_type"]
                    if isinstance(ctype, bytes):
                        ctype = ctype.decode()
                    del_action = row["fk_delete_action"]
                    if isinstance(del_action, bytes):
                        del_action = del_action.decode()
                    normalized_del = del_action if ctype == "f" else None
                    constraints_by_table.setdefault(row["table_name"], {})[
                        row["constraint_name"]
                    ] = (ctype, normalized_del)

                index_rows = conn.execute(
                    text(
                        """
                        SELECT tablename, indexname, indexdef
                        FROM pg_indexes
                        WHERE schemaname = current_schema()
                          AND tablename = ANY(:tables)
                        """
                    ),
                    {"tables": sorted(CATALOGUE_TABLES)},
                ).mappings()
                indexes_by_table: dict[str, dict[str, str]] = {}
                for row in index_rows:
                    indexes_by_table.setdefault(row["tablename"], {})[row["indexname"]] = row[
                        "indexdef"
                    ]

            assert constraints_by_table["categories"] == {
                "pk_categories": ("p", None),
                "uq_categories_slug": ("u", None),
                "fk_categories_parent_id_categories": ("f", "r"),
                "ck_categories_name_non_empty": ("c", None),
                "ck_categories_slug_non_empty": ("c", None),
                "ck_categories_parent_not_self": ("c", None),
                "ck_categories_sort_order_non_negative": ("c", None),
            }
            assert constraints_by_table["products"] == {
                "pk_products": ("p", None),
                "uq_products_slug": ("u", None),
                "fk_products_category_id_categories": ("f", "r"),
                "ck_products_name_non_empty": ("c", None),
                "ck_products_slug_non_empty": ("c", None),
                "ck_products_status_valid": ("c", None),
                "ck_products_media_video_url_non_empty": ("c", None),
            }
            assert constraints_by_table["product_variants"] == {
                "pk_product_variants": ("p", None),
                "uq_product_variants_sku": ("u", None),
                "uq_product_variants_product_id_unit": ("u", None),
                "fk_product_variants_product_id_products": ("f", "r"),
                "ck_product_variants_sku_non_empty": ("c", None),
                "ck_product_variants_label_non_empty": ("c", None),
                "ck_product_variants_unit_non_empty": ("c", None),
                "ck_product_variants_price_minor_non_negative": ("c", None),
                "ck_product_variants_currency_iso_upper": ("c", None),
                "ck_product_variants_sort_order_non_negative": ("c", None),
            }
            assert constraints_by_table["product_media"] == {
                "pk_product_media": ("p", None),
                "fk_product_media_product_id_products": ("f", "c"),
                "ck_product_media_url_non_empty": ("c", None),
                "ck_product_media_media_type_valid": ("c", None),
                "ck_product_media_sort_order_non_negative": ("c", None),
            }

            assert {
                "ix_categories_parent_id",
                "ix_categories_is_active_sort_order_id",
            }.issubset(indexes_by_table["categories"].keys())
            assert {
                "ix_products_category_id_status",
                "ix_products_status_is_featured_created_at_id",
            }.issubset(indexes_by_table["products"].keys())
            assert {
                "ix_product_variants_product_id_is_active_sort_order",
                "ix_product_variants_price_minor",
            }.issubset(indexes_by_table["product_variants"].keys())
            assert {
                "uq_product_media_primary_per_product",
                "ix_product_media_product_id_sort_order",
            }.issubset(indexes_by_table["product_media"].keys())

            primary_idx_def = indexes_by_table["product_media"][
                "uq_product_media_primary_per_product"
            ]
            assert "CREATE UNIQUE INDEX" in primary_idx_def
            assert "WHERE (is_primary = true)" in primary_idx_def

            command.downgrade(cfg, "0001_baseline")

            with engine.connect() as conn:
                downgraded_version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
                remaining_indexes = conn.execute(
                    text(
                        """
                        SELECT indexname
                        FROM pg_indexes
                        WHERE schemaname = current_schema()
                          AND tablename = ANY(:tables)
                        """
                    ),
                    {"tables": sorted(CATALOGUE_TABLES)},
                ).scalars().all()
            assert downgraded_version == "0001_baseline"
            assert CATALOGUE_TABLES.isdisjoint(set(inspect(engine).get_table_names()))
            assert remaining_indexes == []

            command.upgrade(cfg, "head")
            with engine.connect() as conn:
                reupgraded_version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
            assert reupgraded_version == "0002_catalogue_schema"
            assert CATALOGUE_TABLES.issubset(set(inspect(engine).get_table_names()))
        finally:
            command.upgrade(cfg, "head")
    finally:
        engine.dispose()
