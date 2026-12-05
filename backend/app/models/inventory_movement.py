"""InventoryMovement ORM model for the append-only inventory stock ledger."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.product_variant import ProductVariant
    from app.models.user import User


class InventoryMovement(Base):
    """Append-only stock ledger recording every inventory balance mutation."""

    __tablename__ = "inventory_movements"
    __table_args__ = (
        CheckConstraint(
            "movement_type IN "
            "('admin_adjustment', 'reserve', 'release', 'capture', 'restock', 'expire')",
            name="movement_type_valid",
        ),
        CheckConstraint("resulting_on_hand >= 0", name="resulting_on_hand_non_negative"),
        CheckConstraint("resulting_reserved >= 0", name="resulting_reserved_non_negative"),
        CheckConstraint(
            "resulting_reserved <= resulting_on_hand",
            name="resulting_reserved_lte_on_hand",
        ),
        CheckConstraint(r"reason ~ '\S'", name="reason_non_empty"),
        CheckConstraint(
            r"reference_type IS NULL OR reference_type ~ '\S'",
            name="reference_type_non_empty",
        ),
        Index(
            "ix_inventory_movements_variant_id_created_at_id",
            "variant_id",
            "created_at",
            "id",
        ),
        Index(
            "ix_inventory_movements_reference_type_reference_id",
            "reference_type",
            "reference_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    variant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("product_variants.id", ondelete="RESTRICT"),
        nullable=False,
    )
    movement_type: Mapped[str] = mapped_column(String(32), nullable=False)
    delta_on_hand: Mapped[int] = mapped_column(Integer, nullable=False)
    delta_reserved: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    resulting_on_hand: Mapped[int] = mapped_column(Integer, nullable=False)
    resulting_reserved: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
        default=None,
    )
    reference_type: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
        default=None,
    )
    reference_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
        default=None,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    variant: Mapped[ProductVariant] = relationship("ProductVariant")
    actor_user: Mapped[User | None] = relationship("User")
