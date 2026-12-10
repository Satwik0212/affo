"""ORM model for configurable delivery slots and booking capacity."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, time

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Index,
    Integer,
    String,
    Time,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DeliverySlot(Base):
    """Admin-configured delivery time slot with capacity and Asia/Kolkata cutoff."""

    __tablename__ = "delivery_slots"
    __table_args__ = (
        CheckConstraint(r"label ~ '\S'", name="label_non_empty"),
        CheckConstraint("capacity >= 0", name="capacity_non_negative"),
        CheckConstraint("reserved_count >= 0", name="reserved_count_non_negative"),
        CheckConstraint("reserved_count <= capacity", name="reserved_lte_capacity"),
        CheckConstraint("start_time < end_time", name="start_before_end"),
        Index(
            "ix_delivery_slots_date_active_start",
            "slot_date",
            "is_active",
            "start_time",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slot_date: Mapped[date] = mapped_column(Date, nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    cutoff_time: Mapped[time] = mapped_column(Time, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    reserved_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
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

    @property
    def remaining_capacity(self) -> int:
        """Return remaining bookable capacity for this slot."""
        return max(0, self.capacity - self.reserved_count)
