"""Admin data-export endpoints (CSV and ZIP)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.models.user import User
from app.services import exports as exports_service

router = APIRouter(prefix="/admin/exports", tags=["admin-exports"])


def _csv_response(stream: Iterator[bytes], filename: str) -> StreamingResponse:
    return StreamingResponse(
        stream,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.get("/products.csv")
def export_products_csv(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    category_id: Annotated[str | None, Query()] = None,
    status: Annotated[Literal["draft", "active", "archived"] | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=120)] = None,
) -> StreamingResponse:
    """Export products and variants as UTF-8 CSV."""
    stream = exports_service.export_products_csv(
        db,
        admin_user_id=admin_user.id,
        category_id=category_id,
        status=status,
        q=q,
    )
    return _csv_response(stream, "products.csv")


@router.get("/inventory.csv")
def export_inventory_csv(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    product_id: Annotated[str | None, Query()] = None,
    category_id: Annotated[str | None, Query()] = None,
    low_stock_only: Annotated[bool, Query()] = False,
    q: Annotated[str | None, Query(max_length=120)] = None,
) -> StreamingResponse:
    """Export inventory balances as UTF-8 CSV."""
    stream = exports_service.export_inventory_csv(
        db,
        admin_user_id=admin_user.id,
        product_id=product_id,
        category_id=category_id,
        low_stock_only=low_stock_only,
        q=q,
    )
    return _csv_response(stream, "inventory.csv")


@router.get("/customers.csv")
def export_customers_csv(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str | None, Query(max_length=120)] = None,
    status: Annotated[
        Literal["active", "suspended", "pending_deletion", "deleted"] | None,
        Query(),
    ] = None,
) -> StreamingResponse:
    """Export customer accounts (excluding credentials/sessions) as UTF-8 CSV."""
    stream = exports_service.export_customers_csv(
        db,
        admin_user_id=admin_user.id,
        q=q,
        status=status,
    )
    return _csv_response(stream, "customers.csv")


@router.get("/orders.csv")
def export_orders_csv(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
    all_time: Annotated[bool, Query()] = False,
    status: Annotated[str | None, Query(max_length=32)] = None,
    payment_status: Annotated[str | None, Query(max_length=32)] = None,
) -> StreamingResponse:
    """Export authoritative orders as UTF-8 CSV."""
    stream = exports_service.export_orders_csv(
        db,
        admin_user_id=admin_user.id,
        start_date=start_date,
        end_date=end_date,
        all_time=all_time,
        status=status,
        payment_status=payment_status,
    )
    return _csv_response(stream, "orders.csv")


@router.get("/delivery-slots.csv")
def export_delivery_slots_csv(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    slot_date: Annotated[date | None, Query()] = None,
    is_active: Annotated[bool | None, Query()] = None,
) -> StreamingResponse:
    """Export delivery slots as UTF-8 CSV."""
    stream = exports_service.export_delivery_slots_csv(
        db,
        admin_user_id=admin_user.id,
        slot_date=slot_date,
        is_active=is_active,
    )
    return _csv_response(stream, "delivery-slots.csv")


@router.get("/serviceability.csv")
def export_serviceability_csv(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    pincode: Annotated[str | None, Query(max_length=12)] = None,
    is_active: Annotated[bool | None, Query()] = None,
) -> StreamingResponse:
    """Export serviceable PIN codes as UTF-8 CSV."""
    stream = exports_service.export_serviceability_csv(
        db,
        admin_user_id=admin_user.id,
        pincode=pincode,
        is_active=is_active,
    )
    return _csv_response(stream, "serviceability.csv")


@router.get("/notifications.csv")
def export_notifications_csv(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    is_read: Annotated[bool | None, Query()] = None,
    channel: Annotated[Literal["in_app", "email", "sms", "whatsapp"] | None, Query()] = None,
) -> StreamingResponse:
    """Export admin notifications as UTF-8 CSV."""
    stream = exports_service.export_notifications_csv(
        db,
        admin_user_id=admin_user.id,
        is_read=is_read,
        channel=channel,
    )
    return _csv_response(stream, "notifications.csv")


@router.get("/audit-events.csv")
def export_audit_events_csv(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    action: Annotated[str | None, Query(max_length=120)] = None,
    entity_type: Annotated[str | None, Query(max_length=64)] = None,
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
) -> StreamingResponse:
    """Export redacted audit events as UTF-8 CSV."""
    stream = exports_service.export_audit_events_csv(
        db,
        admin_user_id=admin_user.id,
        action=action,
        entity_type=entity_type,
        start_date=start_date,
        end_date=end_date,
    )
    return _csv_response(stream, "audit-events.csv")


@router.get("/all.zip")
def export_all_zip(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
    all_time: Annotated[bool, Query()] = False,
) -> Response:
    """Export all 8 CSV datasets bundled into a single ZIP archive."""
    zip_bytes = exports_service.export_all_zip(
        db,
        admin_user_id=admin_user.id,
        start_date=start_date,
        end_date=end_date,
        all_time=all_time,
    )
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="annapurna-exports-all.zip"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )
