"""CheckoutQuote and CheckoutQuoteItem ORM models for advisory pre-order pricing snapshots."""

from __future__ import annotations

import uuid
from datetime import datetime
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
    from app.models.address import Address
    from app.models.delivery_slot import DeliverySlot
    from app.models.product_variant import ProductVariant
    from app.models.user import User


class CheckoutQuote(Base):
    """Advisory pre-order price and availability snapshot (does not reserve stock)."""

    __tablename__ = "checkout_quotes"
    __table_args__ = (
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
        CheckConstraint("jsonb_typeof(issues) = 'array'", name="issues_array"),
        Index("ix_checkout_quotes_user_id_created_at", "user_id", "created_at"),
        Index("ix_checkout_quotes_expires_at", "expires_at"),
        Index("ix_checkout_quotes_address_id", "address_id"),
        Index("ix_checkout_quotes_slot_id", "slot_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    address_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("addresses.id", ondelete="RESTRICT"),
        nullable=False,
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
    issues: Mapped[list[Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped[User] = relationship("User")
    address: Mapped[Address] = relationship("Address")
    slot: Mapped[DeliverySlot | None] = relationship("DeliverySlot")
    items: Mapped[list[CheckoutQuoteItem]] = relationship(
        "CheckoutQuoteItem",
        back_populates="quote",
        order_by="CheckoutQuoteItem.id.asc()",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CheckoutQuoteItem(Base):
    """Line item snapshot inside an advisory checkout quote."""

    __tablename__ = "checkout_quote_items"
    __table_args__ = (
        UniqueConstraint("quote_id", "variant_id"),
        CheckConstraint(r"name_snapshot ~ '\S'", name="name_snapshot_non_empty"),
        CheckConstraint("quantity >= 1", name="quantity_positive"),
        CheckConstraint("unit_price_minor >= 0", name="unit_price_minor_non_negative"),
        CheckConstraint("line_total_minor >= 0", name="line_total_minor_non_negative"),
        CheckConstraint(
            "char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'",
            name="currency_iso_upper",
        ),
        Index("ix_checkout_quote_items_variant_id", "variant_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    quote_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("checkout_quotes.id", ondelete="CASCADE"),
        nullable=False,
    )
    variant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("product_variants.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name_snapshot: Mapped[str] = mapped_column(String(200), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    line_total_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
        server_default=text("'INR'"),
    )

    quote: Mapped[CheckoutQuote] = relationship("CheckoutQuote", back_populates="items")
    variant: Mapped[ProductVariant] = relationship("ProductVariant")
