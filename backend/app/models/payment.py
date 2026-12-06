"""PaymentAttempt ORM model for provider-neutral order payment attempts."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.order import Order
    from app.models.payment_event import PaymentEvent


class PaymentAttempt(Base):
    """Provider-neutral payment attempt linked to an order."""

    __tablename__ = "payment_attempts"
    __table_args__ = (
        CheckConstraint(r"provider IS NULL OR provider ~ '\S'", name="provider_non_empty"),
        CheckConstraint(
            r"provider_order_id IS NULL OR provider_order_id ~ '\S'",
            name="provider_order_id_non_empty",
        ),
        CheckConstraint(r"payment_method ~ '\S'", name="payment_method_non_empty"),
        CheckConstraint("amount_minor >= 0", name="amount_minor_non_negative"),
        CheckConstraint(
            "char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'",
            name="currency_iso_upper",
        ),
        CheckConstraint(
            "status IN ('pending', 'authorized', 'captured', 'failed', "
            "'cod_pending', 'refunded', 'partially_refunded')",
            name="status_valid",
        ),
        Index("ix_payment_attempts_order_id_created_at", "order_id", "created_at"),
        Index("ix_payment_attempts_status_created_at", "status", "created_at"),
        Index(
            "uq_payment_attempts_provider_provider_order_id",
            "provider",
            "provider_order_id",
            unique=True,
            postgresql_where=text("provider IS NOT NULL AND provider_order_id IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("orders.id", ondelete="RESTRICT"),
        nullable=False,
    )
    provider: Mapped[str | None] = mapped_column(String(64), nullable=True, default=None)
    provider_order_id: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        default=None,
    )
    payment_method: Mapped[str] = mapped_column(String(32), nullable=False)
    amount_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
        server_default=text("'INR'"),
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="pending",
        server_default=text("'pending'"),
    )
    payment_action: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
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

    order: Mapped[Order] = relationship("Order", back_populates="payment_attempts")
    events: Mapped[list[PaymentEvent]] = relationship(
        "PaymentEvent",
        back_populates="payment_attempt",
        order_by="PaymentEvent.created_at.asc(), PaymentEvent.id.asc()",
        passive_deletes=True,
    )
