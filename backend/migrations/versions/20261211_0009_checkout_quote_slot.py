"""Add delivery slot reference and snapshot to checkout quotes.

Revision ID: 0009_checkout_quote_slot
Revises: 0008_delivery_slots
Create Date: 2026-12-11 00:40:00+05:30
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0009_checkout_quote_slot"
down_revision = "0008_delivery_slots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "checkout_quotes",
        sa.Column("slot_id", sa.Uuid(), nullable=True),
    )
    op.add_column(
        "checkout_quotes",
        sa.Column("slot_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_foreign_key(
        "fk_checkout_quotes_slot_id_delivery_slots",
        "checkout_quotes",
        "delivery_slots",
        ["slot_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index(
        "ix_checkout_quotes_slot_id",
        "checkout_quotes",
        ["slot_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_checkout_quotes_slot_id", table_name="checkout_quotes")
    op.drop_constraint(
        "fk_checkout_quotes_slot_id_delivery_slots",
        "checkout_quotes",
        type_="foreignkey",
    )
    op.drop_column("checkout_quotes", "slot_snapshot")
    op.drop_column("checkout_quotes", "slot_id")
