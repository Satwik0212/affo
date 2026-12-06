"""Shared API schemas matching frontend/src/lib/api/types.ts."""

from typing import Literal

from pydantic import BaseModel


class Money(BaseModel):
    """Monetary value represented in minor units (e.g., paise for INR)."""

    currency: str = "INR"
    amount_minor: int


class PaginatedList[T](BaseModel):
    """Cursor-paginated response envelope."""

    items: list[T]
    next_cursor: str | None = None
    has_more: bool = False
    total_count: int | None = None


class ApiErrorField(BaseModel):
    """Field-level validation error entry."""

    field: str
    message: str


class ApiErrorDetail(BaseModel):
    """Structured error payload inside ApiErrorResponse."""

    code: str
    message: str
    request_id: str | None = None
    fields: list[ApiErrorField] | None = None


class ApiErrorResponse(BaseModel):
    """Top-level API error envelope."""

    error: ApiErrorDetail


class HealthResponse(BaseModel):
    """Health check response payload."""

    status: Literal["ok"] = "ok"
    mode: Literal["api"] = "api"
