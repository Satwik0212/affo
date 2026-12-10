"""Configurable PIN serviceability schema.

Revision ID: 0007_serviceability
Revises: 0006_engagement_ops_schema
Create Date: 2026-12-10 20:55:00+05:30
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0007_serviceability"
down_revision = "0006_engagement_ops_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "serviceable_pincodes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("pincode", sa.String(length=6), nullable=False),
        sa.Column("city", sa.String(length=120), nullable=False),
        sa.Column("state", sa.String(length=120), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "min_order_minor",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "delivery_fee_minor",
            sa.Integer(),
            server_default=sa.text("0"),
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
        sa.PrimaryKeyConstraint("id", name="pk_serviceable_pincodes"),
        sa.UniqueConstraint("pincode", name="uq_serviceable_pincodes_pincode"),
        sa.CheckConstraint(
            r"pincode ~ '^[0-9]{6}$'",
            name="ck_serviceable_pincodes_pincode_six_digits",
        ),
        sa.CheckConstraint(
            r"city ~ '\S'",
            name="ck_serviceable_pincodes_city_non_empty",
        ),
        sa.CheckConstraint(
            r"state ~ '\S'",
            name="ck_serviceable_pincodes_state_non_empty",
        ),
        sa.CheckConstraint(
            "min_order_minor >= 0",
            name="ck_serviceable_pincodes_min_order_non_negative",
        ),
        sa.CheckConstraint(
            "delivery_fee_minor >= 0",
            name="ck_serviceable_pincodes_delivery_fee_non_negative",
        ),
    )
    op.create_index(
        "ix_serviceable_pincodes_is_active_pincode",
        "serviceable_pincodes",
        ["is_active", "pincode"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_serviceable_pincodes_is_active_pincode",
        table_name="serviceable_pincodes",
    )
    op.drop_table("serviceable_pincodes")
