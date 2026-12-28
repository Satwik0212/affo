"""FastAPI dependencies for CSRF validation and endpoint rate limiting."""

from fastapi import Request

from app.core.csrf import verify_csrf_origin
from app.core.rate_limit import enforce_rate_limit


def require_csrf_origin(request: Request) -> None:
    """FastAPI dependency enforcing Origin/Referer checks on cookie-authenticated mutations."""
    verify_csrf_origin(request)


def rate_limit_login(request: Request) -> None:
    """Rate limit dependency for login attempts."""
    enforce_rate_limit(request, "login")


def rate_limit_register(request: Request) -> None:
    """Rate limit dependency for registration attempts."""
    enforce_rate_limit(request, "register")


def rate_limit_checkout_quote(request: Request) -> None:
    """Rate limit dependency for checkout quote requests."""
    enforce_rate_limit(request, "checkout_quote")


def rate_limit_orders(request: Request) -> None:
    """Rate limit dependency for order creation requests."""
    enforce_rate_limit(request, "orders")


def rate_limit_order_proof_imagekit_auth(request: Request) -> None:
    """Rate limit dependency for customer UPI payment proof ImageKit upload auth."""
    enforce_rate_limit(request, "order_proof_imagekit_auth")


def rate_limit_order_payment_proof(request: Request) -> None:
    """Rate limit dependency for customer UPI payment proof submissions."""
    enforce_rate_limit(request, "order_payment_proof")


def rate_limit_contact(request: Request) -> None:
    """Rate limit dependency for contact form requests."""
    enforce_rate_limit(request, "contact")
