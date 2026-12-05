"""Product ORM model representing normalized catalogue products."""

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
    Text,
    UniqueConstraint,
    Uuid,
    false,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.product_media import ProductMedia
    from app.models.product_variant import ProductVariant


class Product(Base):
    """Catalogue product belonging to a category with variants and media."""

    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("slug"),
        CheckConstraint(r"name ~ '\S'", name="name_non_empty"),
        CheckConstraint(r"slug ~ '\S'", name="slug_non_empty"),
        CheckConstraint("status IN ('draft', 'active', 'archived')", name="status_valid"),
        CheckConstraint(
            r"media_video_url IS NULL OR media_video_url ~ '\S'",
            name="media_video_url_non_empty",
        ),
        Index("ix_products_category_id_status", "category_id", "status"),
        Index(
            "ix_products_status_is_featured_created_at_id",
            "status",
            "is_featured",
            "created_at",
            "id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default=text("''"),
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="draft",
        server_default=text("'draft'"),
    )
    is_featured: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    media_video_url: Mapped[str | None] = mapped_column(
        String(500),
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

    category: Mapped[Category] = relationship("Category", back_populates="products")
    variants: Mapped[list[ProductVariant]] = relationship(
        "ProductVariant",
        back_populates="product",
        order_by="ProductVariant.sort_order.asc(), ProductVariant.id.asc()",
        passive_deletes="all",
    )
    media: Mapped[list[ProductMedia]] = relationship(
        "ProductMedia",
        back_populates="product",
        order_by=(
            "ProductMedia.is_primary.desc(), "
            "ProductMedia.sort_order.asc(), "
            "ProductMedia.created_at.asc(), "
            "ProductMedia.id.asc()"
        ),
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
