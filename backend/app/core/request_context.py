"""Request-scoped correlation context."""

from contextvars import ContextVar, Token
from uuid import uuid4

_request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)


def get_request_id() -> str | None:
    """Return the active request ID for the current execution context."""
    return _request_id_ctx.get()


def set_request_id(request_id: str | None) -> Token[str | None]:
    """Bind a request ID to the current execution context."""
    return _request_id_ctx.set(request_id)


def reset_request_id(token: Token[str | None]) -> None:
    """Restore the previous request ID context using its token."""
    _request_id_ctx.reset(token)


def generate_request_id() -> str:
    """Generate a new opaque request correlation ID."""
    return uuid4().hex
