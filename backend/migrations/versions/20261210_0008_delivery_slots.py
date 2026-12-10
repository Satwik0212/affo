"""Configurable delivery slots and capacity schema.

Revision ID: 0008_delivery_slots
Revises: 0007_serviceability
Create Date: 2026-12-10 21:30:00+05:30
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0008_delivery_slots"
down_revision = "0007_serviceability"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "delivery_slots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slot_date", sa.Date(), nullable=False),
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("cutoff_time", sa.Time(), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column(
            "reserved_count",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_delivery_slots"),
        sa.CheckConstraint(
            r"label ~ '\S'",
            name="ck_delivery_slots_label_non_empty",
        ),
        sa.CheckConstraint(
            "capacity >= 0",
            name="ck_delivery_slots_capacity_non_negative",
        ),
        sa.CheckConstraint(
            "reserved_count >= 0",
            name="ck_delivery_slots_reserved_count_non_negative",
        ),
        sa.CheckConstraint(
            "reserved_count <= capacity",
            name="ck_delivery_slots_reserved_lte_capacity",
        ),
        sa.CheckConstraint(
            "start_time < end_time",
            name="ck_delivery_slots_start_before_end",
        ),
    )
    op.create_index(
        "ix_delivery_slots_date_active_start",
        "delivery_slots",
        ["slot_date", "is_active", "start_time"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_delivery_slots_date_active_start",
        table_name="delivery_slots",
    )
    op.drop_table("delivery_slots")
