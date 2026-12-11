"""Add delivery slot reference and snapshot to orders.

Revision ID: 0010_order_slot_snapshot
Revises: 0009_checkout_quote_slot
Create Date: 2026-12-11 06:25:00+05:30
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0010_order_slot_snapshot"
down_revision = "0009_checkout_quote_slot"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "orders",
        sa.Column("slot_id", sa.Uuid(), nullable=True),
    )
    op.add_column(
        "orders",
        sa.Column("slot_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_foreign_key(
        "fk_orders_slot_id_delivery_slots",
        "orders",
        "delivery_slots",
        ["slot_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index(
        "ix_orders_slot_id",
        "orders",
        ["slot_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_orders_slot_id", table_name="orders")
    op.drop_constraint(
        "fk_orders_slot_id_delivery_slots",
        "orders",
        type_="foreignkey",
    )
    op.drop_column("orders", "slot_snapshot")
    op.drop_column("orders", "slot_id")
