"""ORM model for configurable PIN code serviceability."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ServiceablePincode(Base):
    """Configured delivery PIN code with status and delivery fee metadata."""

    __tablename__ = "serviceable_pincodes"
    __table_args__ = (
        UniqueConstraint("pincode", name="uq_serviceable_pincodes_pincode"),
        CheckConstraint(r"pincode ~ '^[0-9]{6}$'", name="pincode_six_digits"),
        CheckConstraint(r"city ~ '\S'", name="city_non_empty"),
        CheckConstraint(r"state ~ '\S'", name="state_non_empty"),
        CheckConstraint("min_order_minor >= 0", name="min_order_non_negative"),
        CheckConstraint("delivery_fee_minor >= 0", name="delivery_fee_non_negative"),
        Index("ix_serviceable_pincodes_is_active_pincode", "is_active", "pincode"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pincode: Mapped[str] = mapped_column(String(6), nullable=False)
    city: Mapped[str] = mapped_column(String(120), nullable=False)
    state: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    min_order_minor: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    delivery_fee_minor: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True, default=None)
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
