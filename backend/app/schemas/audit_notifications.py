"""Schemas for F24 audit events and internal admin notifications."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class AdminAuditEventItem(BaseModel):
    """Sanitized administrative/operational audit event record."""

    id: str
    actor_user_id: str | None = None
    action: str
    entity_type: str
    entity_id: str | None = None
    request_id: str | None = None
    payload: dict[str, Any]
    created_at: datetime


class AdminNotificationCreatePayload(BaseModel):
    """Create an internal admin notification."""

    target_user_id: str | None = None
    channel: Literal["in_app", "email", "sms", "whatsapp"] = "in_app"
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=4000)


class AdminNotificationItem(BaseModel):
    """Internal admin notification record."""

    id: str
    user_id: str
    channel: str
    title: str
    body: str
    is_read: bool
    read_at: datetime | None = None
    created_at: datetime


class AdminNotificationListResponse(BaseModel):
    """Paginated admin notification list with unread count."""

    items: list[AdminNotificationItem]
    unread_count: int
    next_cursor: str | None = None
    has_more: bool = False


class AdminNotificationBulkReadResponse(BaseModel):
    """Result of marking all unread notifications as read."""

    marked_count: int
    unread_count: int


class CustomerNotificationItem(BaseModel):
    """Customer-facing notification record."""

    id: str
    channel: str
    title: str
    body: str
    is_read: bool
    read_at: datetime | None = None
    created_at: datetime


class CustomerNotificationListResponse(BaseModel):
    """Paginated customer notification list with unread count."""

    items: list[CustomerNotificationItem]
    unread_count: int
    next_cursor: str | None = None
    has_more: bool = False


class CustomerNotificationBulkReadResponse(BaseModel):
    """Result of marking all unread customer notifications as read."""

    marked_count: int
    unread_count: int
