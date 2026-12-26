"""Add nullable compare_at_price_minor to product_variants.

Revision ID: 0011_variant_compare_at_price
Revises: 0010_order_slot_snapshot
Create Date: 2026-12-26 12:55:00+05:30
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0011_variant_compare_at_price"
down_revision = "0010_order_slot_snapshot"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "product_variants",
        sa.Column("compare_at_price_minor", sa.Integer(), nullable=True),
    )
    op.create_check_constraint(
        "ck_product_variants_compare_at_price_gt_price",
        "product_variants",
        "compare_at_price_minor IS NULL OR compare_at_price_minor > price_minor",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_product_variants_compare_at_price_gt_price",
        "product_variants",
        type_="check",
    )
    op.drop_column("product_variants", "compare_at_price_minor")
