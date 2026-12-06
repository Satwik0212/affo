"""Admin order management and COD capture endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.api.v1.endpoints.orders import _to_order_detail, _to_order_summary
from app.core.errors import NotFoundError
from app.db.session import get_db
from app.models.user import User
from app.repositories import orders as orders_repo
from app.schemas.admin import AdminCodCapturePayload, AdminOrderStatusPayload
from app.schemas.common import PaginatedList
from app.schemas.order import OrderDetail, OrderSummary
from app.services import orders as orders_service
from app.services import payments as payments_service

router = APIRouter(prefix="/admin/orders", tags=["admin-orders"])


def _run_status_transition_sync(
    sync_db: Session,
    *,
    order_id: uuid.UUID,
    to_status: str,
    actor_user_id: uuid.UUID,
    reason: str | None,
) -> OrderDetail:
    order = orders_service.transition_order_status(
        sync_db,
        order_id=order_id,
        to_status=to_status,
        actor_user_id=actor_user_id,
        reason=reason,
    )
    return _to_order_detail(order)


def _run_cod_capture_sync(
    sync_db: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str,
) -> OrderDetail:
    order = payments_service.capture_cod_payment(
        sync_db,
        order_id=order_id,
        actor_user_id=actor_user_id,
        reason=reason,
    )
    return _to_order_detail(order)


@router.get("", response_model=PaginatedList[OrderSummary])
async def get_admin_orders(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
    status: str | None = Query(default=None),
    cursor: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
) -> PaginatedList[OrderSummary]:
    """List orders for admin operations."""
    rows, next_cursor = await orders_repo.list_admin_orders(
        db,
        status=status,
        cursor=cursor,
        limit=limit,
    )
    return PaginatedList(
        items=[_to_order_summary(order) for order in rows],
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )


@router.get("/{order_id}", response_model=OrderDetail)
async def get_admin_order_by_id(
    order_id: str,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderDetail:
    """Return full order details for admin review."""
    try:
        parsed_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    order = await orders_repo.get_admin_order_by_id(db, parsed_id)
    if order is None:
        raise NotFoundError(f"Order {order_id} not found")
    return _to_order_detail(order)


@router.patch("/{order_id}/status", response_model=OrderDetail)
async def update_admin_order_status(
    order_id: str,
    payload: AdminOrderStatusPayload,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> OrderDetail:
    """Transition an order's lifecycle status as an admin."""
    try:
        parsed_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    detail = await db.run_sync(
        lambda sync_db: _run_status_transition_sync(
            sync_db,
            order_id=parsed_id,
            to_status=payload.status,
            actor_user_id=admin_user.id,
            reason=payload.reason,
        )
    )
    await db.commit()
    return detail


@router.post("/{order_id}/cod-capture", response_model=OrderDetail)
async def capture_admin_cod_payment(
    order_id: str,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
    payload: AdminCodCapturePayload | None = None,
) -> OrderDetail:
    """Mark a COD order's payment as captured by an admin."""
    try:
        parsed_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    reason = (
        payload.reason.strip()
        if payload and payload.reason and payload.reason.strip()
        else "Admin COD payment captured"
    )
    detail = await db.run_sync(
        lambda sync_db: _run_cod_capture_sync(
            sync_db,
            order_id=parsed_id,
            actor_user_id=admin_user.id,
            reason=reason,
        )
    )
    await db.commit()
    return detail
