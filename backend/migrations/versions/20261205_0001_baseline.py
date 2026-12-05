"""Baseline database foundation revision.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-05 00:00:00+00:00
"""

from collections.abc import Sequence

revision: str = "0001_baseline"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Establish the initial Alembic baseline head without domain tables."""
    pass


def downgrade() -> None:
    """Revert the initial Alembic baseline head."""
    pass
