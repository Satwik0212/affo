"""Security response headers middleware and helper."""

from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings

BASE_SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
}


def apply_security_headers(response: Response, *, is_production: bool = False) -> Response:
    """Attach standard security headers to an HTTP response."""
    for header, value in BASE_SECURITY_HEADERS.items():
        response.headers.setdefault(header, value)
    if is_production:
        response.headers.setdefault(
            "Strict-Transport-Security",
            "max-age=31536000; includeSubDomains",
        )
    return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware that applies security response headers to every response."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        settings = get_settings()
        return apply_security_headers(response, is_production=settings.is_production)
