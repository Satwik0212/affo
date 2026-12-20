"""Origin-based CSRF protection for cookie-authenticated mutations."""

import logging
from urllib.parse import urlparse

from fastapi import Request

from app.core.config import Settings, get_settings
from app.core.errors import DomainError

logger = logging.getLogger(__name__)
_MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def _normalize_origin(raw_url: str) -> str | None:
    """Extract normalized scheme://netloc from an Origin or Referer header."""
    parsed = urlparse(raw_url.strip())
    if not parsed.scheme or not parsed.netloc:
        return None
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


def verify_csrf_origin(
    request: Request,
    settings: Settings | None = None,
    *,
    allow_testclient_without_origin: bool = False,
) -> None:
    """Validate Origin/Referer on cookie-authenticated mutating requests.

    Raises DomainError(403) when a mutating request carries the session cookie
    without a trusted Origin/Referer matching configured CORS origins.
    """
    active_settings = settings or get_settings()
    if request.method.upper() not in _MUTATING_METHODS:
        return

    raw_origin = request.headers.get("origin") or request.headers.get("referer")
    has_session_cookie = active_settings.session_cookie_name in request.cookies

    if not has_session_cookie and not raw_origin:
        return

    if not raw_origin:
        is_testclient = (
            not active_settings.is_production
            and request.client is not None
            and request.client.host == "testclient"
        )
        if allow_testclient_without_origin and is_testclient:
            return
        logger.warning(
            "CSRF origin missing on cookie-authenticated %s %s",
            request.method,
            request.url.path,
        )
        raise DomainError(
            status_code=403,
            code="csrf_origin_missing",
            message="Origin or Referer header is required for cookie-authenticated mutations.",
        )

    origin = _normalize_origin(raw_origin)
    allowed_origins = {
        norm
        for item in active_settings.cors_origins
        if (norm := _normalize_origin(item)) is not None
    }
    if origin is None or origin not in allowed_origins:
        logger.warning(
            "CSRF origin rejected on cookie-authenticated %s %s",
            request.method,
            request.url.path,
        )
        raise DomainError(
            status_code=403,
            code="csrf_origin_invalid",
            message="Request origin is not allowed.",
        )
