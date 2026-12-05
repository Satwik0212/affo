"""ProductMedia ORM model for ordered product gallery images and video references."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Uuid,
    false,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.product import Product


class ProductMedia(Base):
    """Media reference attached to a product with at most one primary item per product."""

    __tablename__ = "product_media"
    __table_args__ = (
        CheckConstraint(r"url ~ '\S'", name="url_non_empty"),
        CheckConstraint("media_type IN ('image', 'video')", name="media_type_valid"),
        CheckConstraint("sort_order >= 0", name="sort_order_non_negative"),
        Index(
            "uq_product_media_primary_per_product",
            "product_id",
            unique=True,
            postgresql_where=text("is_primary = true"),
        ),
        Index(
            "ix_product_media_product_id_sort_order",
            "product_id",
            "is_primary",
            "sort_order",
            "created_at",
            "id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
    )
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    alt_text: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="",
        server_default=text("''"),
    )
    media_type: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="image",
        server_default=text("'image'"),
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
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

    product: Mapped[Product] = relationship("Product", back_populates="media")
