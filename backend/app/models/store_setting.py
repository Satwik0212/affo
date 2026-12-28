"""StoreSetting ORM model for singleton storefront configuration (e.g. UPI QR)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class StoreSetting(Base):
    """Singleton store-wide settings row (id = 1)."""

    __tablename__ = "store_settings"
    __table_args__ = (
        CheckConstraint("id = 1", name="singleton_row"),
        CheckConstraint(
            "upi_qr_image_url IS NULL OR upi_qr_image_url ~ '^https://'",
            name="upi_qr_image_url_https",
        ),
        CheckConstraint(
            r"upi_id IS NULL OR upi_id ~ '\S'",
            name="upi_id_non_empty",
        ),
        CheckConstraint(
            r"upi_payee_name IS NULL OR upi_payee_name ~ '\S'",
            name="upi_payee_name_non_empty",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False, default=1)
    upi_qr_image_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        default=None,
    )
    upi_id: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
        default=None,
    )
    upi_payee_name: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
        default=None,
    )
    updated_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        default=None,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=lambda: datetime.now(UTC),
    )
