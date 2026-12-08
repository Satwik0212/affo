"""Admin customer administration service.

Note on deferred policy:
- Destructive account deletion / PII anonymization (transitioning to
  ``status='deleted'`` or ``DeletionRequest.status='completed'``) is deferred
  pending owner/legal data-retention policy approval.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Literal

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, ValidationDomainError
from app.models.deletion_request import DeletionRequest
from app.models.user import User
from app.repositories import customers as customers_repo
from app.schemas.admin import (
    AdminCustomerDetail,
    AdminCustomerSummary,
    AdminDeletionRequestSummary,
)
from app.schemas.common import PaginatedList

ALLOWED_ADMIN_STATUS_TRANSITIONS: dict[str, set[str]] = {
    "active": {"suspended"},
    "suspended": {"active"},
}


def _to_customer_summary(user: User) -> AdminCustomerSummary:
    return AdminCustomerSummary(
        id=str(user.id),
        name=user.name,
        phone=user.phone,
        email=user.email,
        status=user.status,
        created_at=user.created_at,
    )


def _to_deletion_summary(req: DeletionRequest) -> AdminDeletionRequestSummary:
    return AdminDeletionRequestSummary(
        id=str(req.id),
        status=req.status,
        submitted_at=req.submitted_at,
        resolved_at=req.resolved_at,
    )


def list_customers(
    session: Session,
    *,
    query: str | None = None,
    status: str | None = None,
    cursor: str | None = None,
    limit: int = 20,
) -> PaginatedList[AdminCustomerSummary]:
    """List customers with cursor pagination and normalized search."""
    rows, next_cursor = customers_repo.list_customers(
        session,
        query=query,
        status=status,
        cursor=cursor,
        limit=limit,
    )
    return PaginatedList(
        items=[_to_customer_summary(user) for user in rows],
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )


def get_customer_detail(
    session: Session,
    *,
    customer_id: uuid.UUID,
) -> AdminCustomerDetail:
    """Return safe, intentional customer details without secrets or tokens."""
    customer = customers_repo.get_customer_by_id(session, customer_id)
    if customer is None:
        raise NotFoundError(f"Customer {customer_id} was not found.")

    order_count = customers_repo.count_customer_orders(session, customer_id)
    deletion_requests = customers_repo.list_customer_deletion_requests(session, customer_id)

    return AdminCustomerDetail(
        id=str(customer.id),
        name=customer.name,
        phone=customer.phone,
        email=customer.email,
        status=customer.status,
        phone_verified_at=customer.phone_verified_at,
        email_verified_at=customer.email_verified_at,
        created_at=customer.created_at,
        updated_at=customer.updated_at,
        order_count=order_count,
        deletion_requests=[_to_deletion_summary(req) for req in deletion_requests],
    )


def update_customer_status(
    session: Session,
    *,
    customer_id: uuid.UUID,
    target_status: Literal["active", "suspended"],
    reason: str,
    actor_user_id: uuid.UUID,
    expected_updated_at: datetime | None = None,
) -> AdminCustomerDetail:
    """Transition a customer between active and suspended with auditability."""
    clean_reason = reason.strip()
    if not clean_reason:
        raise ValidationDomainError(
            "Status change reason is required.",
            fields=[{"field": "reason", "message": "Reason cannot be blank."}],
        )

    customer = customers_repo.get_customer_for_update(session, customer_id)
    if customer is None:
        raise NotFoundError(f"Customer {customer_id} was not found.")

    if expected_updated_at is not None and customer.updated_at != expected_updated_at:
        raise ConflictError("Customer record was modified concurrently. Please refresh and retry.")

    if customer.status == target_status:
        raise ConflictError(f"Customer is already in '{target_status}' status.")

    allowed_targets = ALLOWED_ADMIN_STATUS_TRANSITIONS.get(customer.status, set())
    if target_status not in allowed_targets:
        raise ConflictError(
            f"Cannot transition customer from '{customer.status}' to '{target_status}'."
        )

    previous_status = customer.status
    now = datetime.now(UTC)
    customer.status = target_status
    customer.updated_at = now

    revoked_sessions = 0
    if target_status == "suspended":
        revoked_sessions = customers_repo.revoke_active_sessions(
            session,
            user_id=customer.id,
            now=now,
        )

    customers_repo.add_audit_event(
        session,
        actor_user_id=actor_user_id,
        action="customer.status_updated",
        entity_type="customer",
        entity_id=str(customer.id),
        payload={
            "from_status": previous_status,
            "to_status": target_status,
            "reason": clean_reason,
            "revoked_sessions": revoked_sessions,
        },
    )
    session.flush()
    return get_customer_detail(session, customer_id=customer.id)


def resolve_deletion_request(
    session: Session,
    *,
    customer_id: uuid.UUID,
    request_id: uuid.UUID,
    action: Literal["approve", "reject"],
    actor_user_id: uuid.UUID,
    reason: str | None = None,
) -> AdminCustomerDetail:
    """Approve or reject a pending customer deletion request without destructive purge."""
    customer = customers_repo.get_customer_for_update(session, customer_id)
    if customer is None:
        raise NotFoundError(f"Customer {customer_id} was not found.")

    deletion_req = customers_repo.get_deletion_request_for_update(
        session,
        customer_id=customer_id,
        request_id=request_id,
    )
    if deletion_req is None:
        raise NotFoundError(f"Deletion request {request_id} was not found.")

    if deletion_req.status != "pending":
        raise ConflictError(
            f"Deletion request is already '{deletion_req.status}' and cannot be resolved."
        )

    now = datetime.now(UTC)
    clean_reason = reason.strip() if reason and reason.strip() else None

    if action == "approve":
        deletion_req.status = "approved"
        deletion_req.resolved_at = now
    else:
        deletion_req.status = "rejected"
        deletion_req.resolved_at = now
        if customer.status == "pending_deletion":
            customer.status = "active"
            customer.updated_at = now

    audit_action = (
        "customer.deletion_request_approved"
        if action == "approve"
        else "customer.deletion_request_rejected"
    )
    customers_repo.add_audit_event(
        session,
        actor_user_id=actor_user_id,
        action=audit_action,
        entity_type="deletion_request",
        entity_id=str(deletion_req.id),
        payload={
            "customer_id": str(customer.id),
            "new_request_status": deletion_req.status,
            "customer_status": customer.status,
            "reason": clean_reason,
        },
    )
    session.flush()
    return get_customer_detail(session, customer_id=customer.id)
