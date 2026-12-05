"""FastAPI-free domain exceptions with HTTP-aligned status semantics."""

from __future__ import annotations


class DomainError(Exception):
    """Base domain exception carrying HTTP-aligned status and error code metadata."""

    code: str = "domain_error"
    status_code: int = 400

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        status_code: int | None = None,
        fields: list[dict[str, str]] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code
        self.fields = fields


class ValidationDomainError(DomainError):
    """Raised when domain inputs fail validation rules."""

    code = "validation_error"
    status_code = 422


class AuthorizationError(DomainError):
    """Raised when an actor is not authorized to perform an operation."""

    code = "forbidden"
    status_code = 403


class NotFoundError(DomainError):
    """Raised when a requested domain entity does not exist."""

    code = "not_found"
    status_code = 404


class ConflictError(DomainError):
    """Raised when an operation conflicts with current domain state."""

    code = "conflict"
    status_code = 409


class InvalidStateTransitionError(ConflictError):
    """Raised when an entity state transition is not permitted."""

    code = "invalid_state_transition"
    status_code = 409


class IdempotencyConflictError(ConflictError):
    """Raised when an idempotency key is reused with a different request payload."""

    code = "idempotency_conflict"
    status_code = 409


class InsufficientStockError(ConflictError):
    """Raised when available inventory is insufficient to reserve requested quantities."""

    code = "insufficient_stock"
    status_code = 409


class ReservationExpiredError(ConflictError):
    """Raised when attempting to capture an expired inventory reservation."""

    code = "reservation_expired"
    status_code = 409
