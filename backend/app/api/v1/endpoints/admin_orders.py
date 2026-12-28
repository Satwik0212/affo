"""Admin order management and COD capture endpoints."""

import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.api.v1.endpoints.orders import _to_order_detail, _to_order_summary
from app.core.errors import NotFoundError
from app.db.session import get_db
from app.models.user import User
from app.repositories import orders as orders_repo
from app.schemas.admin import (
    AdminCodCapturePayload,
    AdminCodRefusalPayload,
    AdminOrderStatusPayload,
    AdminUpiActionPayload,
)
from app.schemas.common import PaginatedList
from app.schemas.order import OrderDetail, OrderSummary
from app.services import checkout as checkout_service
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
    effective_reason = reason
    if to_status == "cancelled" and (not effective_reason or not effective_reason.strip()):
        effective_reason = "Cancelled by admin"
    order = orders_service.transition_order_status(
        sync_db,
        order_id=order_id,
        to_status=to_status,
        actor_user_id=actor_user_id,
        reason=effective_reason,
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


def _run_cod_refusal_sync(
    sync_db: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str,
) -> OrderDetail:
    order = payments_service.refuse_cod_payment(
        sync_db,
        order_id=order_id,
        actor_user_id=actor_user_id,
        reason=reason,
    )
    return _to_order_detail(order)


def _execute_cod_action(
    db: Session,
    *,
    order_id: str,
    admin_user: User,
    action: str,
    raw_reason: str | None,
    default_reason: str,
    idempotency_key: str | None,
    runner_fn: Callable[..., OrderDetail],
) -> OrderDetail:
    try:
        parsed_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    reason = raw_reason.strip() if raw_reason and raw_reason.strip() else default_reason

    def _apply() -> OrderDetail:
        return runner_fn(
            db,
            order_id=parsed_id,
            actor_user_id=admin_user.id,
            reason=reason,
        )

    if idempotency_key is not None and idempotency_key.strip():
        request_hash = checkout_service.compute_request_hash(
            {
                "order_id": str(parsed_id),
                "action": action,
                "reason": reason,
            }
        )
        result = checkout_service.execute_idempotent(
            db,
            user_id=admin_user.id,
            scope=f"admin_cod_{action}:{parsed_id}",
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            handler=lambda: (200, _apply().model_dump(mode="json")),
        )
        db.commit()
        return OrderDetail.model_validate(result.body)

    detail = _apply()
    db.commit()
    return detail


@router.get("", response_model=PaginatedList[OrderSummary])
def get_admin_orders(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    status: str | None = Query(default=None),
    cursor: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
) -> PaginatedList[OrderSummary]:
    """List orders for admin operations."""
    rows, next_cursor = orders_repo.list_admin_orders(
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
def get_admin_order_by_id(
    order_id: str,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderDetail:
    """Return full order details for admin review."""
    try:
        parsed_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    order = orders_repo.get_admin_order_by_id(db, parsed_id)
    if order is None:
        raise NotFoundError(f"Order {order_id} not found")
    return _to_order_detail(order)


@router.patch("/{order_id}/status", response_model=OrderDetail)
def update_admin_order_status(
    order_id: str,
    payload: AdminOrderStatusPayload,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderDetail:
    """Transition an order's lifecycle status as an admin."""
    try:
        parsed_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    detail = _run_status_transition_sync(
        db,
        order_id=parsed_id,
        to_status=payload.status,
        actor_user_id=admin_user.id,
        reason=payload.reason,
    )
    db.commit()
    return detail


@router.post("/{order_id}/cod-capture", response_model=OrderDetail)
def capture_admin_cod_payment(
    order_id: str,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    payload: AdminCodCapturePayload | None = None,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> OrderDetail:
    """Mark a COD order's payment as captured by an admin."""
    return _execute_cod_action(
        db,
        order_id=order_id,
        admin_user=admin_user,
        action="capture",
        raw_reason=payload.reason if payload else None,
        default_reason="Admin COD payment captured",
        idempotency_key=idempotency_key,
        runner_fn=_run_cod_capture_sync,
    )


@router.post("/{order_id}/cod-refusal", response_model=OrderDetail)
def refuse_admin_cod_payment(
    order_id: str,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    payload: AdminCodRefusalPayload | None = None,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> OrderDetail:
    """Record COD payment refusal by an admin, failing the order and releasing stock."""
    return _execute_cod_action(
        db,
        order_id=order_id,
        admin_user=admin_user,
        action="refusal",
        raw_reason=payload.reason if payload else None,
        default_reason="COD payment refused at delivery",
        idempotency_key=idempotency_key,
        runner_fn=_run_cod_refusal_sync,
    )


def _run_upi_confirm_sync(
    sync_db: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str,
) -> OrderDetail:
    order = payments_service.confirm_upi_payment(
        sync_db,
        order_id=order_id,
        actor_user_id=actor_user_id,
        reason=reason,
    )
    return _to_order_detail(order)


def _run_upi_reject_sync(
    sync_db: Session,
    *,
    order_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    reason: str,
) -> OrderDetail:
    order = payments_service.reject_upi_payment(
        sync_db,
        order_id=order_id,
        actor_user_id=actor_user_id,
        reason=reason,
    )
    return _to_order_detail(order)


def _execute_upi_action(
    db: Session,
    *,
    order_id: str,
    admin_user: User,
    action: str,
    raw_reason: str | None,
    default_reason: str,
    idempotency_key: str | None,
    runner_fn: Callable[..., OrderDetail],
) -> OrderDetail:
    try:
        parsed_id = uuid.UUID(order_id)
    except ValueError as exc:
        raise NotFoundError(f"Order {order_id} not found") from exc

    reason = raw_reason.strip() if raw_reason and raw_reason.strip() else default_reason

    def _apply() -> OrderDetail:
        return runner_fn(
            db,
            order_id=parsed_id,
            actor_user_id=admin_user.id,
            reason=reason,
        )

    if idempotency_key is not None and idempotency_key.strip():
        request_hash = checkout_service.compute_request_hash(
            {
                "order_id": str(parsed_id),
                "action": action,
                "reason": reason,
            }
        )
        result = checkout_service.execute_idempotent(
            db,
            user_id=admin_user.id,
            scope=f"admin_upi_{action}:{parsed_id}",
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            handler=lambda: (200, _apply().model_dump(mode="json")),
        )
        db.commit()
        return OrderDetail.model_validate(result.body)

    detail = _apply()
    db.commit()
    return detail


@router.post("/{order_id}/upi-confirm", response_model=OrderDetail)
def confirm_admin_upi_payment(
    order_id: str,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    payload: AdminUpiActionPayload | None = None,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> OrderDetail:
    """Confirm and capture a pending UPI QR order payment as an admin."""
    return _execute_upi_action(
        db,
        order_id=order_id,
        admin_user=admin_user,
        action="confirm",
        raw_reason=payload.reason if payload else None,
        default_reason="UPI payment confirmed by admin",
        idempotency_key=idempotency_key,
        runner_fn=_run_upi_confirm_sync,
    )


@router.post("/{order_id}/upi-reject", response_model=OrderDetail)
def reject_admin_upi_payment(
    order_id: str,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    payload: AdminUpiActionPayload | None = None,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> OrderDetail:
    """Reject a pending UPI QR order payment, cancelling and releasing stock/slot."""
    return _execute_upi_action(
        db,
        order_id=order_id,
        admin_user=admin_user,
        action="reject",
        raw_reason=payload.reason if payload else None,
        default_reason="UPI payment rejected by admin",
        idempotency_key=idempotency_key,
        runner_fn=_run_upi_reject_sync,
    )
