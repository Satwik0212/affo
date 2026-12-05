"""Create S2 catalogue schema tables, constraints, and indexes.

Revision ID: 0002_catalogue_schema
Revises: 0001_baseline
Create Date: 2026-12-05 08:30:00+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_catalogue_schema"
down_revision: str | Sequence[str] | None = "0001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create categories, products, product_variants, and product_media tables."""
    op.create_table(
        "categories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("parent_id", sa.Uuid(), nullable=True),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_categories"),
        sa.ForeignKeyConstraint(
            ["parent_id"],
            ["categories.id"],
            name="fk_categories_parent_id_categories",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("slug", name="uq_categories_slug"),
        sa.CheckConstraint(
            r"name ~ '\S'",
            name=op.f("ck_categories_name_non_empty"),
        ),
        sa.CheckConstraint(
            r"slug ~ '\S'",
            name=op.f("ck_categories_slug_non_empty"),
        ),
        sa.CheckConstraint(
            "parent_id IS NULL OR parent_id <> id",
            name=op.f("ck_categories_parent_not_self"),
        ),
        sa.CheckConstraint(
            "sort_order >= 0",
            name=op.f("ck_categories_sort_order_non_negative"),
        ),
    )
    op.create_index("ix_categories_parent_id", "categories", ["parent_id"], unique=False)
    op.create_index(
        "ix_categories_is_active_sort_order_id",
        "categories",
        ["is_active", "sort_order", "id"],
        unique=False,
    )

    op.create_table(
        "products",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), server_default=sa.text("''"), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'draft'"),
            nullable=False,
        ),
        sa.Column("is_featured", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("media_video_url", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_products"),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.id"],
            name="fk_products_category_id_categories",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("slug", name="uq_products_slug"),
        sa.CheckConstraint(
            r"name ~ '\S'",
            name=op.f("ck_products_name_non_empty"),
        ),
        sa.CheckConstraint(
            r"slug ~ '\S'",
            name=op.f("ck_products_slug_non_empty"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'active', 'archived')",
            name=op.f("ck_products_status_valid"),
        ),
        sa.CheckConstraint(
            r"media_video_url IS NULL OR media_video_url ~ '\S'",
            name=op.f("ck_products_media_video_url_non_empty"),
        ),
    )
    op.create_index(
        "ix_products_category_id_status",
        "products",
        ["category_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_products_status_is_featured_created_at_id",
        "products",
        ["status", "is_featured", "created_at", "id"],
        unique=False,
    )

    op.create_table(
        "product_variants",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("sku", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column("unit", sa.String(length=120), nullable=False),
        sa.Column("price_minor", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), server_default=sa.text("'INR'"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_product_variants"),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name="fk_product_variants_product_id_products",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("sku", name="uq_product_variants_sku"),
        sa.UniqueConstraint("product_id", "unit", name="uq_product_variants_product_id_unit"),
        sa.CheckConstraint(
            r"sku ~ '\S'",
            name=op.f("ck_product_variants_sku_non_empty"),
        ),
        sa.CheckConstraint(
            r"label ~ '\S'",
            name=op.f("ck_product_variants_label_non_empty"),
        ),
        sa.CheckConstraint(
            r"unit ~ '\S'",
            name=op.f("ck_product_variants_unit_non_empty"),
        ),
        sa.CheckConstraint(
            "price_minor >= 0",
            name=op.f("ck_product_variants_price_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'",
            name=op.f("ck_product_variants_currency_iso_upper"),
        ),
        sa.CheckConstraint(
            "sort_order >= 0",
            name=op.f("ck_product_variants_sort_order_non_negative"),
        ),
    )
    op.create_index(
        "ix_product_variants_product_id_is_active_sort_order",
        "product_variants",
        ["product_id", "is_active", "sort_order"],
        unique=False,
    )
    op.create_index(
        "ix_product_variants_price_minor",
        "product_variants",
        ["price_minor"],
        unique=False,
    )

    op.create_table(
        "product_media",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("url", sa.String(length=500), nullable=False),
        sa.Column("alt_text", sa.String(length=255), server_default=sa.text("''"), nullable=False),
        sa.Column(
            "media_type",
            sa.String(length=16),
            server_default=sa.text("'image'"),
            nullable=False,
        ),
        sa.Column("is_primary", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_product_media"),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name="fk_product_media_product_id_products",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            r"url ~ '\S'",
            name=op.f("ck_product_media_url_non_empty"),
        ),
        sa.CheckConstraint(
            "media_type IN ('image', 'video')",
            name=op.f("ck_product_media_media_type_valid"),
        ),
        sa.CheckConstraint(
            "sort_order >= 0",
            name=op.f("ck_product_media_sort_order_non_negative"),
        ),
    )
    op.create_index(
        "uq_product_media_primary_per_product",
        "product_media",
        ["product_id"],
        unique=True,
        postgresql_where=sa.text("is_primary = true"),
    )
    op.create_index(
        "ix_product_media_product_id_sort_order",
        "product_media",
        ["product_id", "is_primary", "sort_order", "created_at", "id"],
        unique=False,
    )


def downgrade() -> None:
    """Drop catalogue tables and indexes in reverse dependency order."""
    op.drop_index("ix_product_media_product_id_sort_order", table_name="product_media")
    op.drop_index("uq_product_media_primary_per_product", table_name="product_media")
    op.drop_table("product_media")

    op.drop_index("ix_product_variants_price_minor", table_name="product_variants")
    op.drop_index(
        "ix_product_variants_product_id_is_active_sort_order",
        table_name="product_variants",
    )
    op.drop_table("product_variants")

    op.drop_index("ix_products_status_is_featured_created_at_id", table_name="products")
    op.drop_index("ix_products_category_id_status", table_name="products")
    op.drop_table("products")

    op.drop_index("ix_categories_is_active_sort_order_id", table_name="categories")
    op.drop_index("ix_categories_parent_id", table_name="categories")
    op.drop_table("categories")
