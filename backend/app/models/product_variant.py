"""ProductVariant ORM model representing sellable pack variants and SKUs."""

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
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.product import Product


class ProductVariant(Base):
    """Sellable pack variant of a product with unique SKU and integer minor price."""

    __tablename__ = "product_variants"
    __table_args__ = (
        UniqueConstraint("sku"),
        UniqueConstraint("product_id", "unit"),
        CheckConstraint(r"sku ~ '\S'", name="sku_non_empty"),
        CheckConstraint(r"label ~ '\S'", name="label_non_empty"),
        CheckConstraint(r"unit ~ '\S'", name="unit_non_empty"),
        CheckConstraint("price_minor >= 0", name="price_minor_non_negative"),
        CheckConstraint(
            "compare_at_price_minor IS NULL OR compare_at_price_minor > price_minor",
            name="compare_at_price_gt_price",
        ),
        CheckConstraint(
            "char_length(currency) = 3 AND currency = upper(currency) AND currency ~ '^[A-Z]{3}$'",
            name="currency_iso_upper",
        ),
        CheckConstraint("sort_order >= 0", name="sort_order_non_negative"),
        Index(
            "ix_product_variants_product_id_is_active_sort_order",
            "product_id",
            "is_active",
            "sort_order",
        ),
        Index("ix_product_variants_price_minor", "price_minor"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
    )
    sku: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    unit: Mapped[str] = mapped_column(String(120), nullable=False)
    price_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    compare_at_price_minor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
        server_default=text("'INR'"),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true(),
    )
    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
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

    product: Mapped[Product] = relationship("Product", back_populates="variants")
