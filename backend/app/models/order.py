"""Order ORM model for customer orders with immutable pricing and address snapshots."""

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
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.checkout_quote import CheckoutQuote
    from app.models.delivery_slot import DeliverySlot
    from app.models.inventory_reservation import InventoryReservation
    from app.models.order_event import OrderStatusEvent
    from app.models.order_item import OrderItem
    from app.models.payment import PaymentAttempt
    from app.models.user import User


class Order(Base):
    """Customer order record tracking order lifecycle, payment status, and totals."""

    __tablename__ = "orders"
    __table_args__ = (
        UniqueConstraint("order_number"),
        CheckConstraint(r"order_number ~ '\S'", name="order_number_non_empty"),
        CheckConstraint(
            "status IN ('pending_payment', 'confirmed', 'processing', 'packed', "
            "'out_for_delivery', 'delivered', 'cancelled', 'failed')",
            name="status_valid",
        ),
        CheckConstraint(
            "payment_status IN ('pending', 'authorized', 'captured', 'failed', "
            "'cod_pending', 'refunded', 'partially_refunded')",
            name="payment_status_valid",
        ),
        CheckConstraint(r"payment_method ~ '\S'", name="payment_method_non_empty"),
        CheckConstraint(
            "char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'",
            name="currency_iso_upper",
        ),
        CheckConstraint("subtotal_minor >= 0", name="subtotal_minor_non_negative"),
        CheckConstraint("discount_minor >= 0", name="discount_minor_non_negative"),
        CheckConstraint("delivery_fee_minor >= 0", name="delivery_fee_minor_non_negative"),
        CheckConstraint("tax_minor >= 0", name="tax_minor_non_negative"),
        CheckConstraint("total_minor >= 0", name="total_minor_non_negative"),
        CheckConstraint("wallet_applied_minor >= 0", name="wallet_applied_minor_non_negative"),
        CheckConstraint("amount_due_minor >= 0", name="amount_due_minor_non_negative"),
        CheckConstraint(
            "jsonb_typeof(address_snapshot) = 'object'",
            name="address_snapshot_object",
        ),
        CheckConstraint(
            r"cancellation_reason IS NULL OR cancellation_reason ~ '\S'",
            name="cancellation_reason_non_empty",
        ),
        CheckConstraint(
            r"upi_utr IS NULL OR upi_utr ~ '^\d{12}$'",
            name="upi_utr_12_digits",
        ),
        CheckConstraint(
            "upi_screenshot_url IS NULL OR upi_screenshot_url ~ '^https://'",
            name="upi_screenshot_url_https",
        ),
        CheckConstraint(
            "proof_submitted_at IS NULL OR upi_utr IS NOT NULL OR upi_screenshot_url IS NOT NULL",
            name="proof_requires_utr_or_screenshot",
        ),
        Index("ix_orders_user_id_created_at_id", "user_id", "created_at", "id"),
        Index("ix_orders_status_created_at_id", "status", "created_at", "id"),
        Index("ix_orders_quote_id", "quote_id"),
        Index("ix_orders_slot_id", "slot_id"),
        Index(
            "ix_orders_pending_payment_expiry",
            "reservation_expires_at",
            postgresql_where=text("status = 'pending_payment' AND proof_submitted_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_number: Mapped[str] = mapped_column(String(64), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    quote_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("checkout_quotes.id", ondelete="SET NULL"),
        nullable=True,
        default=None,
    )
    slot_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("delivery_slots.id", ondelete="RESTRICT"),
        nullable=True,
        default=None,
    )
    slot_snapshot: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
        nullable=True,
        default=None,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="pending_payment",
        server_default=text("'pending_payment'"),
    )
    payment_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="pending",
        server_default=text("'pending'"),
    )
    payment_method: Mapped[str] = mapped_column(String(32), nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
        server_default=text("'INR'"),
    )
    subtotal_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    discount_minor: Mapped[int] = mapped_column(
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
    tax_minor: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    total_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    wallet_applied_minor: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    amount_due_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    address_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    cancellation_reason: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        default=None,
    )
    reservation_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    upi_utr: Mapped[str | None] = mapped_column(
        String(12),
        nullable=True,
        default=None,
    )
    upi_screenshot_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        default=None,
    )
    proof_submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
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

    user: Mapped[User] = relationship("User")
    quote: Mapped[CheckoutQuote | None] = relationship("CheckoutQuote")
    slot: Mapped[DeliverySlot | None] = relationship("DeliverySlot")
    items: Mapped[list[OrderItem]] = relationship(
        "OrderItem",
        back_populates="order",
        order_by="OrderItem.id.asc()",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    status_events: Mapped[list[OrderStatusEvent]] = relationship(
        "OrderStatusEvent",
        back_populates="order",
        order_by="OrderStatusEvent.created_at.asc(), OrderStatusEvent.id.asc()",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    reservations: Mapped[list[InventoryReservation]] = relationship(
        "InventoryReservation",
        back_populates="order",
        order_by="InventoryReservation.variant_id.asc(), InventoryReservation.id.asc()",
        passive_deletes="all",
    )
    payment_attempts: Mapped[list[PaymentAttempt]] = relationship(
        "PaymentAttempt",
        back_populates="order",
        order_by="PaymentAttempt.created_at.asc(), PaymentAttempt.id.asc()",
        passive_deletes="all",
    )
