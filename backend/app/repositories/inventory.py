"""PostgreSQL queries for admin inventory balances and movement history."""

from __future__ import annotations

import base64
import json
import uuid
from datetime import datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ValidationDomainError
from app.models.inventory import InventoryBalance
from app.models.inventory_movement import InventoryMovement
from app.models.product import Product
from app.models.product_variant import ProductVariant


def _encode_cursor(payload: dict[str, object]) -> str:
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _decode_cursor(cursor: str, *, expected_keys: set[str]) -> dict[str, object]:
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict) or not expected_keys.issubset(data.keys()):
            raise ValueError("Invalid cursor structure.")
        return data
    except Exception as exc:
        raise ValidationDomainError(
            "Invalid pagination cursor.",
            fields=[{"field": "cursor", "message": "Malformed cursor."}],
        ) from exc


def get_variant(session: Session, variant_id: uuid.UUID) -> ProductVariant | None:
    """Fetch a ProductVariant by primary key."""
    return session.get(ProductVariant, variant_id)


def get_balance_for_update(session: Session, variant_id: uuid.UUID) -> InventoryBalance | None:
    """Lock and fetch the InventoryBalance row for a variant using FOR UPDATE."""
    return session.scalar(
        select(InventoryBalance)
        .where(InventoryBalance.variant_id == variant_id)
        .with_for_update()
    )


def list_admin_inventory(
    session: Session,
    *,
    low_stock_only: bool = False,
    low_stock_threshold: int = 5,
    cursor: str | None = None,
    limit: int = 20,
) -> tuple[list[tuple[ProductVariant, Product, InventoryBalance | None]], str | None]:
    """Return cursor-paginated variant inventory rows with optional low-stock filtering."""
    stmt = (
        select(ProductVariant, Product, InventoryBalance)
        .join(Product, ProductVariant.product_id == Product.id)
        .outerjoin(InventoryBalance, InventoryBalance.variant_id == ProductVariant.id)
    )

    if low_stock_only:
        available_expr = (
            func.coalesce(InventoryBalance.on_hand, 0)
            - func.coalesce(InventoryBalance.reserved, 0)
        )
        stmt = stmt.where(available_expr <= low_stock_threshold)

    if cursor is not None:
        token = _decode_cursor(cursor, expected_keys={"name", "sort_order", "id"})
        try:
            c_name = str(token["name"])
            c_sort = int(token["sort_order"])
            c_id = uuid.UUID(str(token["id"]))
        except (TypeError, ValueError) as exc:
            raise ValidationDomainError(
                "Invalid pagination cursor.",
                fields=[{"field": "cursor", "message": "Malformed cursor."}],
            ) from exc

        stmt = stmt.where(
            or_(
                Product.name > c_name,
                and_(Product.name == c_name, ProductVariant.sort_order > c_sort),
                and_(
                    Product.name == c_name,
                    ProductVariant.sort_order == c_sort,
                    ProductVariant.id > c_id,
                ),
            )
        )

    stmt = stmt.order_by(
        Product.name.asc(),
        ProductVariant.sort_order.asc(),
        ProductVariant.id.asc(),
    ).limit(limit + 1)

    rows = list(session.execute(stmt).all())
    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        last_variant, last_product, _ = rows[-1]
        next_cursor = _encode_cursor(
            {
                "name": last_product.name,
                "sort_order": last_variant.sort_order,
                "id": str(last_variant.id),
            }
        )

    return [(v, p, b) for v, p, b in rows], next_cursor


def list_variant_movements(
    session: Session,
    *,
    variant_id: uuid.UUID,
    cursor: str | None = None,
    limit: int = 20,
) -> tuple[list[InventoryMovement], str | None]:
    """Return cursor-paginated append-only inventory movements for a variant."""
    stmt = select(InventoryMovement).where(InventoryMovement.variant_id == variant_id)

    if cursor is not None:
        token = _decode_cursor(cursor, expected_keys={"created_at", "id"})
        try:
            c_created_at = datetime.fromisoformat(str(token["created_at"]))
            c_id = uuid.UUID(str(token["id"]))
        except (TypeError, ValueError) as exc:
            raise ValidationDomainError(
                "Invalid pagination cursor.",
                fields=[{"field": "cursor", "message": "Malformed cursor."}],
            ) from exc

        stmt = stmt.where(
            or_(
                InventoryMovement.created_at < c_created_at,
                and_(
                    InventoryMovement.created_at == c_created_at,
                    InventoryMovement.id < c_id,
                ),
            )
        )

    stmt = stmt.order_by(
        InventoryMovement.created_at.desc(),
        InventoryMovement.id.desc(),
    ).limit(limit + 1)

    rows = list(session.scalars(stmt).all())
    next_cursor: str | None = None
    if len(rows) > limit:
        rows = rows[:limit]
        last = rows[-1]
        next_cursor = _encode_cursor(
            {
                "created_at": last.created_at.isoformat(),
                "id": str(last.id),
            }
        )

    return rows, next_cursor
