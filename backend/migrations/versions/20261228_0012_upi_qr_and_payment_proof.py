"""Add store_settings table and UPI QR payment proof columns to orders.

Revision ID: 0012_upi_qr_and_payment_proof
Revises: 0011_variant_compare_at_price
Create Date: 2026-12-28 16:30:00+05:30
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0012_upi_qr_and_payment_proof"
down_revision = "0011_variant_compare_at_price"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "store_settings",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("upi_qr_image_url", sa.String(length=500), nullable=True),
        sa.Column("upi_id", sa.String(length=120), nullable=True),
        sa.Column("upi_payee_name", sa.String(length=120), nullable=True),
        sa.Column("updated_by_user_id", sa.Uuid(), nullable=True),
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
        sa.PrimaryKeyConstraint("id", name="pk_store_settings"),
        sa.ForeignKeyConstraint(
            ["updated_by_user_id"],
            ["users.id"],
            name="fk_store_settings_updated_by_user_id_users",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint("id = 1", name=op.f("ck_store_settings_singleton_row")),
        sa.CheckConstraint(
            "upi_qr_image_url IS NULL OR upi_qr_image_url ~ '^https://'",
            name=op.f("ck_store_settings_upi_qr_image_url_https"),
        ),
        sa.CheckConstraint(
            r"upi_id IS NULL OR upi_id ~ '\S'",
            name=op.f("ck_store_settings_upi_id_non_empty"),
        ),
        sa.CheckConstraint(
            r"upi_payee_name IS NULL OR upi_payee_name ~ '\S'",
            name=op.f("ck_store_settings_upi_payee_name_non_empty"),
        ),
    )

    op.add_column(
        "orders",
        sa.Column("reservation_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "orders",
        sa.Column("upi_utr", sa.String(length=12), nullable=True),
    )
    op.add_column(
        "orders",
        sa.Column("upi_screenshot_url", sa.String(length=500), nullable=True),
    )
    op.add_column(
        "orders",
        sa.Column("proof_submitted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_check_constraint(
        op.f("ck_orders_upi_utr_12_digits"),
        "orders",
        r"upi_utr IS NULL OR upi_utr ~ '^\d{12}$'",
    )
    op.create_check_constraint(
        op.f("ck_orders_upi_screenshot_url_https"),
        "orders",
        "upi_screenshot_url IS NULL OR upi_screenshot_url ~ '^https://'",
    )
    op.create_check_constraint(
        op.f("ck_orders_proof_requires_utr_or_screenshot"),
        "orders",
        "proof_submitted_at IS NULL OR upi_utr IS NOT NULL OR upi_screenshot_url IS NOT NULL",
    )
    op.create_index(
        "ix_orders_pending_payment_expiry",
        "orders",
        ["reservation_expires_at"],
        unique=False,
        postgresql_where=sa.text("status = 'pending_payment' AND proof_submitted_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_orders_pending_payment_expiry", table_name="orders")
    op.drop_constraint(
        op.f("ck_orders_proof_requires_utr_or_screenshot"),
        "orders",
        type_="check",
    )
    op.drop_constraint(
        op.f("ck_orders_upi_screenshot_url_https"),
        "orders",
        type_="check",
    )
    op.drop_constraint(
        op.f("ck_orders_upi_utr_12_digits"),
        "orders",
        type_="check",
    )
    op.drop_column("orders", "proof_submitted_at")
    op.drop_column("orders", "upi_screenshot_url")
    op.drop_column("orders", "upi_utr")
    op.drop_column("orders", "reservation_expires_at")
    op.drop_table("store_settings")
