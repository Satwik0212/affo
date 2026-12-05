"""Create S5 checkout quotes, inventory reservations, orders, payments, and idempotency schema.

Revision ID: 0005_checkout_orders_payments_schema
Revises: 0004_cart_inventory_schema
Create Date: 2026-12-05 16:30:00+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_checkout_orders_payments_schema"
down_revision: str | Sequence[str] | None = "0004_cart_inventory_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create S5 checkout, order, reservation, payment, and idempotency tables and indexes."""
    op.alter_column(
        "alembic_version",
        "version_num",
        type_=sa.String(length=64),
        existing_type=sa.String(length=32),
        existing_nullable=False,
    )

    op.create_table(
        "checkout_quotes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("address_id", sa.Uuid(), nullable=False),
        sa.Column(
            "currency",
            sa.String(length=3),
            server_default=sa.text("'INR'"),
            nullable=False,
        ),
        sa.Column("subtotal_minor", sa.Integer(), nullable=False),
        sa.Column(
            "discount_minor",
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
        sa.Column(
            "tax_minor",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("total_minor", sa.Integer(), nullable=False),
        sa.Column(
            "wallet_applied_minor",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("amount_due_minor", sa.Integer(), nullable=False),
        sa.Column(
            "issues",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_checkout_quotes"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_checkout_quotes_user_id_users",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["address_id"],
            ["addresses.id"],
            name="fk_checkout_quotes_address_id_addresses",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'",
            name=op.f("ck_checkout_quotes_currency_iso_upper"),
        ),
        sa.CheckConstraint(
            "subtotal_minor >= 0",
            name=op.f("ck_checkout_quotes_subtotal_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "discount_minor >= 0",
            name=op.f("ck_checkout_quotes_discount_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "delivery_fee_minor >= 0",
            name=op.f("ck_checkout_quotes_delivery_fee_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "tax_minor >= 0",
            name=op.f("ck_checkout_quotes_tax_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "total_minor >= 0",
            name=op.f("ck_checkout_quotes_total_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "wallet_applied_minor >= 0",
            name=op.f("ck_checkout_quotes_wallet_applied_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "amount_due_minor >= 0",
            name=op.f("ck_checkout_quotes_amount_due_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(issues) = 'array'",
            name=op.f("ck_checkout_quotes_issues_array"),
        ),
    )
    op.create_index(
        "ix_checkout_quotes_user_id_created_at",
        "checkout_quotes",
        ["user_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_checkout_quotes_expires_at",
        "checkout_quotes",
        ["expires_at"],
        unique=False,
    )
    op.create_index(
        "ix_checkout_quotes_address_id",
        "checkout_quotes",
        ["address_id"],
        unique=False,
    )

    op.create_table(
        "checkout_quote_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("quote_id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.Uuid(), nullable=False),
        sa.Column("name_snapshot", sa.String(length=200), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price_minor", sa.Integer(), nullable=False),
        sa.Column("line_total_minor", sa.Integer(), nullable=False),
        sa.Column(
            "currency",
            sa.String(length=3),
            server_default=sa.text("'INR'"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_checkout_quote_items"),
        sa.ForeignKeyConstraint(
            ["quote_id"],
            ["checkout_quotes.id"],
            name="fk_checkout_quote_items_quote_id_checkout_quotes",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["variant_id"],
            ["product_variants.id"],
            name="fk_checkout_quote_items_variant_id_product_variants",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint(
            "quote_id",
            "variant_id",
            name="uq_checkout_quote_items_quote_id_variant_id",
        ),
        sa.CheckConstraint(
            r"name_snapshot ~ '\S'",
            name=op.f("ck_checkout_quote_items_name_snapshot_non_empty"),
        ),
        sa.CheckConstraint(
            "quantity >= 1",
            name=op.f("ck_checkout_quote_items_quantity_positive"),
        ),
        sa.CheckConstraint(
            "unit_price_minor >= 0",
            name=op.f("ck_checkout_quote_items_unit_price_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "line_total_minor >= 0",
            name=op.f("ck_checkout_quote_items_line_total_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'",
            name=op.f("ck_checkout_quote_items_currency_iso_upper"),
        ),
    )
    op.create_index(
        "ix_checkout_quote_items_variant_id",
        "checkout_quote_items",
        ["variant_id"],
        unique=False,
    )

    op.create_table(
        "orders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("order_number", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("quote_id", sa.Uuid(), nullable=True),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'pending_payment'"),
            nullable=False,
        ),
        sa.Column(
            "payment_status",
            sa.String(length=32),
            server_default=sa.text("'pending'"),
            nullable=False,
        ),
        sa.Column("payment_method", sa.String(length=32), nullable=False),
        sa.Column(
            "currency",
            sa.String(length=3),
            server_default=sa.text("'INR'"),
            nullable=False,
        ),
        sa.Column("subtotal_minor", sa.Integer(), nullable=False),
        sa.Column(
            "discount_minor",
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
        sa.Column(
            "tax_minor",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("total_minor", sa.Integer(), nullable=False),
        sa.Column(
            "wallet_applied_minor",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("amount_due_minor", sa.Integer(), nullable=False),
        sa.Column(
            "address_snapshot",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("cancellation_reason", sa.String(length=500), nullable=True),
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
        sa.PrimaryKeyConstraint("id", name="pk_orders"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_orders_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["quote_id"],
            ["checkout_quotes.id"],
            name="fk_orders_quote_id_checkout_quotes",
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint("order_number", name="uq_orders_order_number"),
        sa.CheckConstraint(
            r"order_number ~ '\S'",
            name=op.f("ck_orders_order_number_non_empty"),
        ),
        sa.CheckConstraint(
            "status IN ('pending_payment', 'confirmed', 'processing', 'packed', "
            "'out_for_delivery', 'delivered', 'cancelled', 'failed')",
            name=op.f("ck_orders_status_valid"),
        ),
        sa.CheckConstraint(
            "payment_status IN ('pending', 'authorized', 'captured', 'failed', "
            "'cod_pending', 'refunded', 'partially_refunded')",
            name=op.f("ck_orders_payment_status_valid"),
        ),
        sa.CheckConstraint(
            r"payment_method ~ '\S'",
            name=op.f("ck_orders_payment_method_non_empty"),
        ),
        sa.CheckConstraint(
            "char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'",
            name=op.f("ck_orders_currency_iso_upper"),
        ),
        sa.CheckConstraint(
            "subtotal_minor >= 0",
            name=op.f("ck_orders_subtotal_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "discount_minor >= 0",
            name=op.f("ck_orders_discount_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "delivery_fee_minor >= 0",
            name=op.f("ck_orders_delivery_fee_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "tax_minor >= 0",
            name=op.f("ck_orders_tax_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "total_minor >= 0",
            name=op.f("ck_orders_total_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "wallet_applied_minor >= 0",
            name=op.f("ck_orders_wallet_applied_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "amount_due_minor >= 0",
            name=op.f("ck_orders_amount_due_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(address_snapshot) = 'object'",
            name=op.f("ck_orders_address_snapshot_object"),
        ),
        sa.CheckConstraint(
            r"cancellation_reason IS NULL OR cancellation_reason ~ '\S'",
            name=op.f("ck_orders_cancellation_reason_non_empty"),
        ),
    )
    op.create_index(
        "ix_orders_user_id_created_at_id",
        "orders",
        ["user_id", "created_at", "id"],
        unique=False,
    )
    op.create_index(
        "ix_orders_status_created_at_id",
        "orders",
        ["status", "created_at", "id"],
        unique=False,
    )
    op.create_index("ix_orders_quote_id", "orders", ["quote_id"], unique=False)

    op.create_table(
        "order_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("order_id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.Uuid(), nullable=False),
        sa.Column("name_snapshot", sa.String(length=200), nullable=False),
        sa.Column("sku_snapshot", sa.String(length=64), nullable=False),
        sa.Column("unit_snapshot", sa.String(length=120), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price_minor", sa.Integer(), nullable=False),
        sa.Column("line_total_minor", sa.Integer(), nullable=False),
        sa.Column(
            "currency",
            sa.String(length=3),
            server_default=sa.text("'INR'"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_order_items"),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name="fk_order_items_order_id_orders",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["variant_id"],
            ["product_variants.id"],
            name="fk_order_items_variant_id_product_variants",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            r"name_snapshot ~ '\S'",
            name=op.f("ck_order_items_name_snapshot_non_empty"),
        ),
        sa.CheckConstraint(
            r"sku_snapshot ~ '\S'",
            name=op.f("ck_order_items_sku_snapshot_non_empty"),
        ),
        sa.CheckConstraint(
            r"unit_snapshot ~ '\S'",
            name=op.f("ck_order_items_unit_snapshot_non_empty"),
        ),
        sa.CheckConstraint(
            "quantity >= 1",
            name=op.f("ck_order_items_quantity_positive"),
        ),
        sa.CheckConstraint(
            "unit_price_minor >= 0",
            name=op.f("ck_order_items_unit_price_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "line_total_minor >= 0",
            name=op.f("ck_order_items_line_total_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'",
            name=op.f("ck_order_items_currency_iso_upper"),
        ),
    )
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"], unique=False)
    op.create_index("ix_order_items_variant_id", "order_items", ["variant_id"], unique=False)

    op.create_table(
        "order_status_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("order_id", sa.Uuid(), nullable=False),
        sa.Column("from_status", sa.String(length=32), nullable=True),
        sa.Column("to_status", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_order_status_events"),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name="fk_order_status_events_order_id_orders",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name="fk_order_status_events_actor_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "from_status IS NULL OR from_status IN ('pending_payment', 'confirmed', "
            "'processing', 'packed', 'out_for_delivery', 'delivered', 'cancelled', 'failed')",
            name=op.f("ck_order_status_events_from_status_valid"),
        ),
        sa.CheckConstraint(
            "to_status IN ('pending_payment', 'confirmed', 'processing', 'packed', "
            "'out_for_delivery', 'delivered', 'cancelled', 'failed')",
            name=op.f("ck_order_status_events_to_status_valid"),
        ),
        sa.CheckConstraint(
            r"reason IS NULL OR reason ~ '\S'",
            name=op.f("ck_order_status_events_reason_non_empty"),
        ),
    )
    op.create_index(
        "ix_order_status_events_order_id_created_at_id",
        "order_status_events",
        ["order_id", "created_at", "id"],
        unique=False,
    )
    op.create_index(
        "ix_order_status_events_actor_user_id",
        "order_status_events",
        ["actor_user_id"],
        unique=False,
    )

    op.create_table(
        "inventory_reservations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("order_id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.Uuid(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.PrimaryKeyConstraint("id", name="pk_inventory_reservations"),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name="fk_inventory_reservations_order_id_orders",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["variant_id"],
            ["product_variants.id"],
            name="fk_inventory_reservations_variant_id_product_variants",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "quantity >= 1",
            name=op.f("ck_inventory_reservations_quantity_positive"),
        ),
        sa.CheckConstraint(
            "status IN ('active', 'captured', 'released', 'expired')",
            name=op.f("ck_inventory_reservations_status_valid"),
        ),
    )
    op.create_index(
        "uq_inventory_reservations_order_variant",
        "inventory_reservations",
        ["order_id", "variant_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_index(
        "ix_inventory_reservations_status_expires_at",
        "inventory_reservations",
        ["status", "expires_at"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_reservations_variant_id",
        "inventory_reservations",
        ["variant_id"],
        unique=False,
    )

    op.create_table(
        "payment_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("order_id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=64), nullable=True),
        sa.Column("provider_order_id", sa.String(length=128), nullable=True),
        sa.Column("payment_method", sa.String(length=32), nullable=False),
        sa.Column("amount_minor", sa.Integer(), nullable=False),
        sa.Column(
            "currency",
            sa.String(length=3),
            server_default=sa.text("'INR'"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'pending'"),
            nullable=False,
        ),
        sa.Column(
            "payment_action",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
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
        sa.PrimaryKeyConstraint("id", name="pk_payment_attempts"),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name="fk_payment_attempts_order_id_orders",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            r"provider IS NULL OR provider ~ '\S'",
            name=op.f("ck_payment_attempts_provider_non_empty"),
        ),
        sa.CheckConstraint(
            r"provider_order_id IS NULL OR provider_order_id ~ '\S'",
            name=op.f("ck_payment_attempts_provider_order_id_non_empty"),
        ),
        sa.CheckConstraint(
            r"payment_method ~ '\S'",
            name=op.f("ck_payment_attempts_payment_method_non_empty"),
        ),
        sa.CheckConstraint(
            "amount_minor >= 0",
            name=op.f("ck_payment_attempts_amount_minor_non_negative"),
        ),
        sa.CheckConstraint(
            "char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'",
            name=op.f("ck_payment_attempts_currency_iso_upper"),
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'authorized', 'captured', 'failed', "
            "'cod_pending', 'refunded', 'partially_refunded')",
            name=op.f("ck_payment_attempts_status_valid"),
        ),
    )
    op.create_index(
        "uq_payment_attempts_provider_provider_order_id",
        "payment_attempts",
        ["provider", "provider_order_id"],
        unique=True,
        postgresql_where=sa.text("provider IS NOT NULL AND provider_order_id IS NOT NULL"),
    )
    op.create_index(
        "ix_payment_attempts_order_id_created_at",
        "payment_attempts",
        ["order_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_payment_attempts_status_created_at",
        "payment_attempts",
        ["status", "created_at"],
        unique=False,
    )

    op.create_table(
        "payment_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("payment_attempt_id", sa.Uuid(), nullable=True),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("provider_event_id", sa.String(length=128), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_payment_events"),
        sa.ForeignKeyConstraint(
            ["payment_attempt_id"],
            ["payment_attempts.id"],
            name="fk_payment_events_payment_attempt_id_payment_attempts",
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint(
            "provider",
            "provider_event_id",
            name="uq_payment_events_provider_provider_event_id",
        ),
        sa.CheckConstraint(
            r"provider ~ '\S'",
            name=op.f("ck_payment_events_provider_non_empty"),
        ),
        sa.CheckConstraint(
            r"provider_event_id ~ '\S'",
            name=op.f("ck_payment_events_provider_event_id_non_empty"),
        ),
        sa.CheckConstraint(
            r"event_type ~ '\S'",
            name=op.f("ck_payment_events_event_type_non_empty"),
        ),
    )
    op.create_index(
        "ix_payment_events_payment_attempt_id",
        "payment_events",
        ["payment_attempt_id"],
        unique=False,
    )
    op.create_index(
        "ix_payment_events_processed_at",
        "payment_events",
        ["processed_at"],
        unique=False,
    )

    op.create_table(
        "idempotency_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("scope", sa.String(length=64), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("request_hash", sa.String(length=128), nullable=False),
        sa.Column("response_status", sa.Integer(), nullable=False),
        sa.Column("response_body", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_idempotency_records"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_idempotency_records_user_id_users",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint(
            "user_id",
            "scope",
            "idempotency_key",
            name="uq_idempotency_records_user_id_scope_idempotency_key",
        ),
        sa.CheckConstraint(
            r"scope ~ '\S'",
            name=op.f("ck_idempotency_records_scope_non_empty"),
        ),
        sa.CheckConstraint(
            r"idempotency_key ~ '\S'",
            name=op.f("ck_idempotency_records_idempotency_key_non_empty"),
        ),
        sa.CheckConstraint(
            r"request_hash ~ '\S'",
            name=op.f("ck_idempotency_records_request_hash_non_empty"),
        ),
        sa.CheckConstraint(
            "response_status >= 100 AND response_status <= 599",
            name=op.f("ck_idempotency_records_response_status_valid"),
        ),
    )
    op.create_index(
        "ix_idempotency_records_expires_at",
        "idempotency_records",
        ["expires_at"],
        unique=False,
    )


def downgrade() -> None:
    """Drop S5 checkout, order, reservation, payment, and idempotency tables and indexes."""
    op.drop_index("ix_idempotency_records_expires_at", table_name="idempotency_records")
    op.drop_table("idempotency_records")

    op.drop_index("ix_payment_events_processed_at", table_name="payment_events")
    op.drop_index("ix_payment_events_payment_attempt_id", table_name="payment_events")
    op.drop_table("payment_events")

    op.drop_index("ix_payment_attempts_status_created_at", table_name="payment_attempts")
    op.drop_index("ix_payment_attempts_order_id_created_at", table_name="payment_attempts")
    op.drop_index(
        "uq_payment_attempts_provider_provider_order_id",
        table_name="payment_attempts",
    )
    op.drop_table("payment_attempts")

    op.drop_index("ix_inventory_reservations_variant_id", table_name="inventory_reservations")
    op.drop_index(
        "ix_inventory_reservations_status_expires_at",
        table_name="inventory_reservations",
    )
    op.drop_index(
        "uq_inventory_reservations_order_variant",
        table_name="inventory_reservations",
    )
    op.drop_table("inventory_reservations")

    op.drop_index(
        "ix_order_status_events_actor_user_id",
        table_name="order_status_events",
    )
    op.drop_index(
        "ix_order_status_events_order_id_created_at_id",
        table_name="order_status_events",
    )
    op.drop_table("order_status_events")

    op.drop_index("ix_order_items_variant_id", table_name="order_items")
    op.drop_index("ix_order_items_order_id", table_name="order_items")
    op.drop_table("order_items")

    op.drop_index("ix_orders_quote_id", table_name="orders")
    op.drop_index("ix_orders_status_created_at_id", table_name="orders")
    op.drop_index("ix_orders_user_id_created_at_id", table_name="orders")
    op.drop_table("orders")

    op.drop_index("ix_checkout_quote_items_variant_id", table_name="checkout_quote_items")
    op.drop_table("checkout_quote_items")

    op.drop_index("ix_checkout_quotes_address_id", table_name="checkout_quotes")
    op.drop_index("ix_checkout_quotes_expires_at", table_name="checkout_quotes")
    op.drop_index("ix_checkout_quotes_user_id_created_at", table_name="checkout_quotes")
    op.drop_table("checkout_quotes")
