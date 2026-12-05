"""Alembic configuration, target-separation safety, and S2/S3/S4 migration lifecycle tests."""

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
IDENTITY_TABLES = {"users", "addresses", "user_sessions", "deletion_requests"}
CART_INVENTORY_TABLES = {"carts", "cart_items", "inventory_balances", "inventory_movements"}
DEFERRED_TABLES = {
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
}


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


def test_alembic_has_single_cart_inventory_head() -> None:
    cfg = _make_alembic_config()
    script = ScriptDirectory.from_config(cfg)
    assert script.get_heads() == ["0004_cart_inventory_schema"]

    cart_inventory_revision = script.get_revision("0004_cart_inventory_schema")
    assert cart_inventory_revision is not None
    assert cart_inventory_revision.down_revision == "0003_identity_schema"

    identity_revision = script.get_revision("0003_identity_schema")
    assert identity_revision is not None
    assert identity_revision.down_revision == "0002_catalogue_schema"

    catalogue_revision = script.get_revision("0002_catalogue_schema")
    assert catalogue_revision is not None
    assert catalogue_revision.down_revision == "0001_baseline"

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
            baseline_tables = set(inspect(engine).get_table_names())
            assert CATALOGUE_TABLES.isdisjoint(baseline_tables)
            assert IDENTITY_TABLES.isdisjoint(baseline_tables)
            assert CART_INVENTORY_TABLES.isdisjoint(baseline_tables)

            command.upgrade(cfg, "0002_catalogue_schema")

            with engine.connect() as conn:
                upgraded_version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
            assert upgraded_version == "0002_catalogue_schema"

            inspector = inspect(engine)
            table_names = set(inspector.get_table_names())
            assert CATALOGUE_TABLES.issubset(table_names)
            assert IDENTITY_TABLES.isdisjoint(table_names)
            assert CART_INVENTORY_TABLES.isdisjoint(table_names)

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

            command.upgrade(cfg, "0002_catalogue_schema")
            command.upgrade(cfg, "0003_identity_schema")

            with engine.connect() as conn:
                s3_version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
            assert s3_version == "0003_identity_schema"

            s3_inspector = inspect(engine)
            s3_table_names = set(s3_inspector.get_table_names())
            assert (CATALOGUE_TABLES | IDENTITY_TABLES).issubset(s3_table_names)
            assert CART_INVENTORY_TABLES.isdisjoint(s3_table_names)
            assert DEFERRED_TABLES.isdisjoint(s3_table_names)

            expected_identity_columns = {
                "users": {
                    "id",
                    "name",
                    "phone",
                    "email",
                    "password_hash",
                    "role",
                    "status",
                    "phone_verified_at",
                    "email_verified_at",
                    "created_at",
                    "updated_at",
                },
                "addresses": {
                    "id",
                    "user_id",
                    "recipient_name",
                    "phone",
                    "line1",
                    "locality",
                    "city",
                    "pincode",
                    "delivery_note",
                    "is_default",
                    "created_at",
                    "updated_at",
                },
                "user_sessions": {
                    "id",
                    "user_id",
                    "token_hash",
                    "expires_at",
                    "revoked_at",
                    "created_at",
                },
                "deletion_requests": {
                    "id",
                    "user_id",
                    "status",
                    "submitted_at",
                    "resolved_at",
                },
            }
            for table_name, cols in expected_identity_columns.items():
                actual_cols = {col["name"] for col in s3_inspector.get_columns(table_name)}
                assert actual_cols == cols

            with engine.connect() as conn:
                s3_constraint_rows = conn.execute(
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
                    {"tables": sorted(IDENTITY_TABLES)},
                ).mappings()
                identity_constraints: dict[str, dict[str, tuple[str, str | None]]] = {}
                for row in s3_constraint_rows:
                    ctype = row["constraint_type"]
                    if isinstance(ctype, bytes):
                        ctype = ctype.decode()
                    del_action = row["fk_delete_action"]
                    if isinstance(del_action, bytes):
                        del_action = del_action.decode()
                    normalized_del = del_action if ctype == "f" else None
                    identity_constraints.setdefault(row["table_name"], {})[
                        row["constraint_name"]
                    ] = (ctype, normalized_del)

                s3_index_rows = conn.execute(
                    text(
                        """
                        SELECT tablename, indexname, indexdef
                        FROM pg_indexes
                        WHERE schemaname = current_schema()
                          AND tablename = ANY(:tables)
                        """
                    ),
                    {"tables": sorted(IDENTITY_TABLES)},
                ).mappings()
                identity_indexes: dict[str, dict[str, str]] = {}
                for row in s3_index_rows:
                    identity_indexes.setdefault(row["tablename"], {})[row["indexname"]] = row[
                        "indexdef"
                    ]

            assert identity_constraints["users"] == {
                "pk_users": ("p", None),
                "uq_users_phone": ("u", None),
                "ck_users_name_non_empty": ("c", None),
                "ck_users_phone_non_empty": ("c", None),
                "ck_users_password_hash_non_empty": ("c", None),
                "ck_users_role_valid": ("c", None),
                "ck_users_status_valid": ("c", None),
            }
            assert identity_constraints["addresses"] == {
                "pk_addresses": ("p", None),
                "fk_addresses_user_id_users": ("f", "c"),
                "ck_addresses_recipient_name_non_empty": ("c", None),
                "ck_addresses_phone_non_empty": ("c", None),
                "ck_addresses_line1_non_empty": ("c", None),
                "ck_addresses_locality_non_empty": ("c", None),
                "ck_addresses_city_non_empty": ("c", None),
                "ck_addresses_pincode_six_digits": ("c", None),
            }
            assert identity_constraints["user_sessions"] == {
                "pk_user_sessions": ("p", None),
                "uq_user_sessions_token_hash": ("u", None),
                "fk_user_sessions_user_id_users": ("f", "c"),
                "ck_user_sessions_token_hash_non_empty": ("c", None),
            }
            assert identity_constraints["deletion_requests"] == {
                "pk_deletion_requests": ("p", None),
                "fk_deletion_requests_user_id_users": ("f", "r"),
                "ck_deletion_requests_status_valid": ("c", None),
            }

            assert {"uq_users_email_lower", "ix_users_role_status"}.issubset(
                identity_indexes["users"].keys()
            )
            assert {"ix_addresses_user_id", "uq_addresses_default_per_user"}.issubset(
                identity_indexes["addresses"].keys()
            )
            assert {"ix_user_sessions_user_id_expires_at"}.issubset(
                identity_indexes["user_sessions"].keys()
            )
            assert {"uq_deletion_requests_pending_per_user"}.issubset(
                identity_indexes["deletion_requests"].keys()
            )

            email_idx_def = identity_indexes["users"]["uq_users_email_lower"].lower()
            assert "create unique index" in email_idx_def
            assert "lower(" in email_idx_def
            assert "email" in email_idx_def
            assert "where (email is not null)" in email_idx_def

            default_addr_idx_def = identity_indexes["addresses"][
                "uq_addresses_default_per_user"
            ].lower()
            assert "create unique index" in default_addr_idx_def
            assert "where (is_default = true)" in default_addr_idx_def

            pending_del_idx_def = identity_indexes["deletion_requests"][
                "uq_deletion_requests_pending_per_user"
            ].lower()
            assert "create unique index" in pending_del_idx_def
            assert "where" in pending_del_idx_def
            assert "status" in pending_del_idx_def
            assert "'pending'" in pending_del_idx_def

            command.downgrade(cfg, "0002_catalogue_schema")

            expected_s3_index_names = [
                "uq_users_email_lower",
                "ix_users_role_status",
                "ix_addresses_user_id",
                "uq_addresses_default_per_user",
                "ix_user_sessions_user_id_expires_at",
                "uq_deletion_requests_pending_per_user",
            ]
            with engine.connect() as conn:
                downgraded_s3_version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
                remaining_s3_indexes = conn.execute(
                    text(
                        """
                        SELECT indexname
                        FROM pg_indexes
                        WHERE schemaname = current_schema()
                          AND (tablename = ANY(:tables) OR indexname = ANY(:index_names))
                        """
                    ),
                    {
                        "tables": sorted(IDENTITY_TABLES),
                        "index_names": expected_s3_index_names,
                    },
                ).scalars().all()
            assert downgraded_s3_version == "0002_catalogue_schema"
            post_s3_downgrade_tables = set(inspect(engine).get_table_names())
            assert IDENTITY_TABLES.isdisjoint(post_s3_downgrade_tables)
            assert CATALOGUE_TABLES.issubset(post_s3_downgrade_tables)
            assert remaining_s3_indexes == []

            command.upgrade(cfg, "0003_identity_schema")
            with engine.connect() as conn:
                reupgraded_s3_version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
            assert reupgraded_s3_version == "0003_identity_schema"
            s3_reupgraded_tables = set(inspect(engine).get_table_names())
            assert (CATALOGUE_TABLES | IDENTITY_TABLES).issubset(s3_reupgraded_tables)
            assert CART_INVENTORY_TABLES.isdisjoint(s3_reupgraded_tables)

            command.upgrade(cfg, "0004_cart_inventory_schema")

            with engine.connect() as conn:
                s4_version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
            assert s4_version == "0004_cart_inventory_schema"

            s4_inspector = inspect(engine)
            s4_table_names = set(s4_inspector.get_table_names())
            assert (
                CATALOGUE_TABLES | IDENTITY_TABLES | CART_INVENTORY_TABLES
            ).issubset(s4_table_names)
            assert DEFERRED_TABLES.isdisjoint(s4_table_names)

            expected_s4_columns = {
                "carts": {
                    "id",
                    "user_id",
                    "created_at",
                    "updated_at",
                },
                "cart_items": {
                    "id",
                    "cart_id",
                    "variant_id",
                    "quantity",
                    "created_at",
                    "updated_at",
                },
                "inventory_balances": {
                    "variant_id",
                    "on_hand",
                    "reserved",
                    "updated_at",
                },
                "inventory_movements": {
                    "id",
                    "variant_id",
                    "movement_type",
                    "delta_on_hand",
                    "delta_reserved",
                    "resulting_on_hand",
                    "resulting_reserved",
                    "reason",
                    "actor_user_id",
                    "reference_type",
                    "reference_id",
                    "created_at",
                },
            }
            for table_name, cols in expected_s4_columns.items():
                actual_cols = {col["name"] for col in s4_inspector.get_columns(table_name)}
                assert actual_cols == cols

            with engine.connect() as conn:
                s4_constraint_rows = conn.execute(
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
                    {"tables": sorted(CART_INVENTORY_TABLES)},
                ).mappings()
                s4_constraints: dict[str, dict[str, tuple[str, str | None]]] = {}
                for row in s4_constraint_rows:
                    ctype = row["constraint_type"]
                    if isinstance(ctype, bytes):
                        ctype = ctype.decode()
                    del_action = row["fk_delete_action"]
                    if isinstance(del_action, bytes):
                        del_action = del_action.decode()
                    normalized_del = del_action if ctype == "f" else None
                    s4_constraints.setdefault(row["table_name"], {})[
                        row["constraint_name"]
                    ] = (ctype, normalized_del)

                s4_index_rows = conn.execute(
                    text(
                        """
                        SELECT tablename, indexname, indexdef
                        FROM pg_indexes
                        WHERE schemaname = current_schema()
                          AND tablename = ANY(:tables)
                        """
                    ),
                    {"tables": sorted(CART_INVENTORY_TABLES)},
                ).mappings()
                s4_indexes: dict[str, dict[str, str]] = {}
                for row in s4_index_rows:
                    s4_indexes.setdefault(row["tablename"], {})[row["indexname"]] = row[
                        "indexdef"
                    ]

            assert s4_constraints["carts"] == {
                "pk_carts": ("p", None),
                "uq_carts_user_id": ("u", None),
                "fk_carts_user_id_users": ("f", "c"),
            }
            assert s4_constraints["cart_items"] == {
                "pk_cart_items": ("p", None),
                "uq_cart_items_cart_id_variant_id": ("u", None),
                "fk_cart_items_cart_id_carts": ("f", "c"),
                "fk_cart_items_variant_id_product_variants": ("f", "r"),
                "ck_cart_items_quantity_positive": ("c", None),
            }
            assert s4_constraints["inventory_balances"] == {
                "pk_inventory_balances": ("p", None),
                "fk_inventory_balances_variant_id_product_variants": ("f", "r"),
                "ck_inventory_balances_on_hand_non_negative": ("c", None),
                "ck_inventory_balances_reserved_non_negative": ("c", None),
                "ck_inventory_balances_reserved_lte_on_hand": ("c", None),
            }
            assert s4_constraints["inventory_movements"] == {
                "pk_inventory_movements": ("p", None),
                "fk_inventory_movements_variant_id_product_variants": ("f", "r"),
                "fk_inventory_movements_actor_user_id_users": ("f", "r"),
                "ck_inventory_movements_movement_type_valid": ("c", None),
                "ck_inventory_movements_resulting_on_hand_non_negative": ("c", None),
                "ck_inventory_movements_resulting_reserved_non_negative": ("c", None),
                "ck_inventory_movements_resulting_reserved_lte_on_hand": ("c", None),
                "ck_inventory_movements_reason_non_empty": ("c", None),
                "ck_inventory_movements_reference_type_non_empty": ("c", None),
            }

            assert {"uq_carts_user_id"}.issubset(s4_indexes["carts"].keys())
            assert {"uq_cart_items_cart_id_variant_id", "ix_cart_items_variant_id"}.issubset(
                s4_indexes["cart_items"].keys()
            )
            assert {
                "ix_inventory_movements_variant_id_created_at_id",
                "ix_inventory_movements_reference_type_reference_id",
            }.issubset(s4_indexes["inventory_movements"].keys())

            command.downgrade(cfg, "0003_identity_schema")

            expected_s4_index_names = [
                "uq_carts_user_id",
                "uq_cart_items_cart_id_variant_id",
                "ix_cart_items_variant_id",
                "ix_inventory_movements_variant_id_created_at_id",
                "ix_inventory_movements_reference_type_reference_id",
            ]
            with engine.connect() as conn:
                downgraded_s4_version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
                remaining_s4_indexes = conn.execute(
                    text(
                        """
                        SELECT indexname
                        FROM pg_indexes
                        WHERE schemaname = current_schema()
                          AND (tablename = ANY(:tables) OR indexname = ANY(:index_names))
                        """
                    ),
                    {
                        "tables": sorted(CART_INVENTORY_TABLES),
                        "index_names": expected_s4_index_names,
                    },
                ).scalars().all()
            assert downgraded_s4_version == "0003_identity_schema"
            post_s4_downgrade_tables = set(inspect(engine).get_table_names())
            assert CART_INVENTORY_TABLES.isdisjoint(post_s4_downgrade_tables)
            assert (CATALOGUE_TABLES | IDENTITY_TABLES).issubset(post_s4_downgrade_tables)
            assert remaining_s4_indexes == []

            command.upgrade(cfg, "head")
            with engine.connect() as conn:
                reupgraded_version = conn.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
            assert reupgraded_version == "0004_cart_inventory_schema"
            final_tables = set(inspect(engine).get_table_names())
            assert (
                CATALOGUE_TABLES | IDENTITY_TABLES | CART_INVENTORY_TABLES
            ).issubset(final_tables)
        finally:
            command.upgrade(cfg, "head")
    finally:
        engine.dispose()
