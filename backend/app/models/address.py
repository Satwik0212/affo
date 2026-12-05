"""Address ORM model for saved customer delivery addresses."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
    false,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class Address(Base):
    """Saved delivery address belonging to a user, with at most one default per user."""

    __tablename__ = "addresses"
    __table_args__ = (
        CheckConstraint(r"recipient_name ~ '\S'", name="recipient_name_non_empty"),
        CheckConstraint(r"phone ~ '\S'", name="phone_non_empty"),
        CheckConstraint(r"line1 ~ '\S'", name="line1_non_empty"),
        CheckConstraint(r"locality ~ '\S'", name="locality_non_empty"),
        CheckConstraint(r"city ~ '\S'", name="city_non_empty"),
        CheckConstraint(r"pincode ~ '^[0-9]{6}$'", name="pincode_six_digits"),
        Index("ix_addresses_user_id", "user_id"),
        Index(
            "uq_addresses_default_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("is_default = true"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    recipient_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    line1: Mapped[str] = mapped_column(String(255), nullable=False)
    locality: Mapped[str] = mapped_column(String(120), nullable=False)
    city: Mapped[str] = mapped_column(String(120), nullable=False)
    pincode: Mapped[str] = mapped_column(String(10), nullable=False)
    delivery_note: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        default=None,
    )
    is_default: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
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

    user: Mapped[User] = relationship("User", back_populates="addresses")
