"""Create S3 identity schema tables, constraints, and indexes.

Revision ID: 0003_identity_schema
Revises: 0002_catalogue_schema
Create Date: 2026-12-05 11:52:40+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_identity_schema"
down_revision: str | Sequence[str] | None = "0002_catalogue_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create users, addresses, user_sessions, and deletion_requests tables."""
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "role",
            sa.String(length=32),
            server_default=sa.text("'customer'"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column("phone_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("phone", name="uq_users_phone"),
        sa.CheckConstraint(
            r"name ~ '\S'",
            name=op.f("ck_users_name_non_empty"),
        ),
        sa.CheckConstraint(
            r"phone ~ '\S'",
            name=op.f("ck_users_phone_non_empty"),
        ),
        sa.CheckConstraint(
            r"password_hash ~ '\S'",
            name=op.f("ck_users_password_hash_non_empty"),
        ),
        sa.CheckConstraint(
            "role IN ('customer', 'admin')",
            name=op.f("ck_users_role_valid"),
        ),
        sa.CheckConstraint(
            "status IN ('active', 'suspended', 'pending_deletion', 'deleted')",
            name=op.f("ck_users_status_valid"),
        ),
    )
    op.create_index(
        "uq_users_email_lower",
        "users",
        [sa.text("lower(email)")],
        unique=True,
        postgresql_where=sa.text("email IS NOT NULL"),
    )
    op.create_index(
        "ix_users_role_status",
        "users",
        ["role", "status"],
        unique=False,
    )

    op.create_table(
        "addresses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("recipient_name", sa.String(length=120), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("line1", sa.String(length=255), nullable=False),
        sa.Column("locality", sa.String(length=120), nullable=False),
        sa.Column("city", sa.String(length=120), nullable=False),
        sa.Column("pincode", sa.String(length=10), nullable=False),
        sa.Column("delivery_note", sa.String(length=500), nullable=True),
        sa.Column("is_default", sa.Boolean(), server_default=sa.false(), nullable=False),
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
        sa.PrimaryKeyConstraint("id", name="pk_addresses"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_addresses_user_id_users",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            r"recipient_name ~ '\S'",
            name=op.f("ck_addresses_recipient_name_non_empty"),
        ),
        sa.CheckConstraint(
            r"phone ~ '\S'",
            name=op.f("ck_addresses_phone_non_empty"),
        ),
        sa.CheckConstraint(
            r"line1 ~ '\S'",
            name=op.f("ck_addresses_line1_non_empty"),
        ),
        sa.CheckConstraint(
            r"locality ~ '\S'",
            name=op.f("ck_addresses_locality_non_empty"),
        ),
        sa.CheckConstraint(
            r"city ~ '\S'",
            name=op.f("ck_addresses_city_non_empty"),
        ),
        sa.CheckConstraint(
            r"pincode ~ '^[0-9]{6}$'",
            name=op.f("ck_addresses_pincode_six_digits"),
        ),
    )
    op.create_index("ix_addresses_user_id", "addresses", ["user_id"], unique=False)
    op.create_index(
        "uq_addresses_default_per_user",
        "addresses",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("is_default = true"),
    )

    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_user_sessions"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_user_sessions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("token_hash", name="uq_user_sessions_token_hash"),
        sa.CheckConstraint(
            r"token_hash ~ '\S'",
            name=op.f("ck_user_sessions_token_hash_non_empty"),
        ),
    )
    op.create_index(
        "ix_user_sessions_user_id_expires_at",
        "user_sessions",
        ["user_id", "expires_at"],
        unique=False,
    )

    op.create_table(
        "deletion_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default=sa.text("'pending'"),
            nullable=False,
        ),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_deletion_requests"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_deletion_requests_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'completed', 'rejected')",
            name=op.f("ck_deletion_requests_status_valid"),
        ),
    )
    op.create_index(
        "uq_deletion_requests_pending_per_user",
        "deletion_requests",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )


def downgrade() -> None:
    """Drop identity tables and indexes in reverse dependency order."""
    op.drop_index("uq_deletion_requests_pending_per_user", table_name="deletion_requests")
    op.drop_table("deletion_requests")

    op.drop_index("ix_user_sessions_user_id_expires_at", table_name="user_sessions")
    op.drop_table("user_sessions")

    op.drop_index("uq_addresses_default_per_user", table_name="addresses")
    op.drop_index("ix_addresses_user_id", table_name="addresses")
    op.drop_table("addresses")

    op.drop_index("ix_users_role_status", table_name="users")
    op.drop_index("uq_users_email_lower", table_name="users")
    op.drop_table("users")
