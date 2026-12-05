"""OrderStatusEvent ORM model for append-only order state transition audit history."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.order import Order
    from app.models.user import User


class OrderStatusEvent(Base):
    """Append-only state transition and audit event for an order."""

    __tablename__ = "order_status_events"
    __table_args__ = (
        CheckConstraint(
            "from_status IS NULL OR from_status IN ('pending_payment', 'confirmed', "
            "'processing', 'packed', 'out_for_delivery', 'delivered', 'cancelled', 'failed')",
            name="from_status_valid",
        ),
        CheckConstraint(
            "to_status IN ('pending_payment', 'confirmed', 'processing', 'packed', "
            "'out_for_delivery', 'delivered', 'cancelled', 'failed')",
            name="to_status_valid",
        ),
        CheckConstraint(r"reason IS NULL OR reason ~ '\S'", name="reason_non_empty"),
        Index(
            "ix_order_status_events_order_id_created_at_id",
            "order_id",
            "created_at",
            "id",
        ),
        Index("ix_order_status_events_actor_user_id", "actor_user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
    )
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True, default=None)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True, default=None)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
        default=None,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    order: Mapped[Order] = relationship("Order", back_populates="status_events")
    actor_user: Mapped[User | None] = relationship("User")
