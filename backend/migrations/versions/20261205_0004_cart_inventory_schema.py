"""Create S4 cart and inventory schema tables, constraints, and indexes.

Revision ID: 0004_cart_inventory_schema
Revises: 0003_identity_schema
Create Date: 2026-12-05 13:20:00+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_cart_inventory_schema"
down_revision: str | Sequence[str] | None = "0003_identity_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create carts, cart_items, inventory_balances, and inventory_movements tables."""
    op.create_table(
        "carts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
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
        sa.PrimaryKeyConstraint("id", name="pk_carts"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_carts_user_id_users",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("user_id", name="uq_carts_user_id"),
    )

    op.create_table(
        "cart_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("cart_id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.Uuid(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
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
        sa.PrimaryKeyConstraint("id", name="pk_cart_items"),
        sa.ForeignKeyConstraint(
            ["cart_id"],
            ["carts.id"],
            name="fk_cart_items_cart_id_carts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["variant_id"],
            ["product_variants.id"],
            name="fk_cart_items_variant_id_product_variants",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("cart_id", "variant_id", name="uq_cart_items_cart_id_variant_id"),
        sa.CheckConstraint(
            "quantity >= 1",
            name=op.f("ck_cart_items_quantity_positive"),
        ),
    )
    op.create_index("ix_cart_items_variant_id", "cart_items", ["variant_id"], unique=False)

    op.create_table(
        "inventory_balances",
        sa.Column("variant_id", sa.Uuid(), nullable=False),
        sa.Column("on_hand", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("reserved", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("variant_id", name="pk_inventory_balances"),
        sa.ForeignKeyConstraint(
            ["variant_id"],
            ["product_variants.id"],
            name="fk_inventory_balances_variant_id_product_variants",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "on_hand >= 0",
            name=op.f("ck_inventory_balances_on_hand_non_negative"),
        ),
        sa.CheckConstraint(
            "reserved >= 0",
            name=op.f("ck_inventory_balances_reserved_non_negative"),
        ),
        sa.CheckConstraint(
            "reserved <= on_hand",
            name=op.f("ck_inventory_balances_reserved_lte_on_hand"),
        ),
    )

    op.create_table(
        "inventory_movements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.Uuid(), nullable=False),
        sa.Column("movement_type", sa.String(length=32), nullable=False),
        sa.Column("delta_on_hand", sa.Integer(), nullable=False),
        sa.Column("delta_reserved", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("resulting_on_hand", sa.Integer(), nullable=False),
        sa.Column("resulting_reserved", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("reference_type", sa.String(length=32), nullable=True),
        sa.Column("reference_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_inventory_movements"),
        sa.ForeignKeyConstraint(
            ["variant_id"],
            ["product_variants.id"],
            name="fk_inventory_movements_variant_id_product_variants",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name="fk_inventory_movements_actor_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "movement_type IN "
            "('admin_adjustment', 'reserve', 'release', 'capture', 'restock', 'expire')",
            name=op.f("ck_inventory_movements_movement_type_valid"),
        ),
        sa.CheckConstraint(
            "resulting_on_hand >= 0",
            name=op.f("ck_inventory_movements_resulting_on_hand_non_negative"),
        ),
        sa.CheckConstraint(
            "resulting_reserved >= 0",
            name=op.f("ck_inventory_movements_resulting_reserved_non_negative"),
        ),
        sa.CheckConstraint(
            "resulting_reserved <= resulting_on_hand",
            name=op.f("ck_inventory_movements_resulting_reserved_lte_on_hand"),
        ),
        sa.CheckConstraint(
            r"reason ~ '\S'",
            name=op.f("ck_inventory_movements_reason_non_empty"),
        ),
        sa.CheckConstraint(
            r"reference_type IS NULL OR reference_type ~ '\S'",
            name=op.f("ck_inventory_movements_reference_type_non_empty"),
        ),
    )
    op.create_index(
        "ix_inventory_movements_variant_id_created_at_id",
        "inventory_movements",
        ["variant_id", "created_at", "id"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_movements_reference_type_reference_id",
        "inventory_movements",
        ["reference_type", "reference_id"],
        unique=False,
    )


def downgrade() -> None:
    """Drop cart and inventory tables and indexes in reverse dependency order."""
    op.drop_index(
        "ix_inventory_movements_reference_type_reference_id",
        table_name="inventory_movements",
    )
    op.drop_index(
        "ix_inventory_movements_variant_id_created_at_id",
        table_name="inventory_movements",
    )
    op.drop_table("inventory_movements")
    op.drop_table("inventory_balances")
    op.drop_index("ix_cart_items_variant_id", table_name="cart_items")
    op.drop_table("cart_items")
    op.drop_table("carts")
