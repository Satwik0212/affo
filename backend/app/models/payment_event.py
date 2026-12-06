"""PaymentEvent ORM model for append-only deduplicated payment webhook/callback events."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.payment import PaymentAttempt


class PaymentEvent(Base):
    """Append-only provider-neutral webhook or callback event log."""

    __tablename__ = "payment_events"
    __table_args__ = (
        UniqueConstraint("provider", "provider_event_id"),
        CheckConstraint(r"provider ~ '\S'", name="provider_non_empty"),
        CheckConstraint(r"provider_event_id ~ '\S'", name="provider_event_id_non_empty"),
        CheckConstraint(r"event_type ~ '\S'", name="event_type_non_empty"),
        Index("ix_payment_events_payment_attempt_id", "payment_attempt_id"),
        Index("ix_payment_events_processed_at", "processed_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payment_attempt_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("payment_attempts.id", ondelete="SET NULL"),
        nullable=True,
        default=None,
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_event_id: Mapped[str] = mapped_column(String(128), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    payment_attempt: Mapped[PaymentAttempt | None] = relationship(
        "PaymentAttempt",
        back_populates="events",
    )
