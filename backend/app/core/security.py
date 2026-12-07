"""Password hashing and opaque session token utilities."""

import hashlib
import hmac
import secrets

_PBKDF2_ALGORITHM = "sha256"
_PBKDF2_ITERATIONS = 600_000
_PBKDF2_PREFIX = "pbkdf2_sha256"


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random salt."""
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac(
        _PBKDF2_ALGORITHM,
        password.encode("utf-8"),
        salt,
        _PBKDF2_ITERATIONS,
    )
    return f"{_PBKDF2_PREFIX}${_PBKDF2_ITERATIONS}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        prefix, iter_str, salt_hex, digest_hex = stored_hash.split("$", 3)
        if prefix != _PBKDF2_PREFIX:
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False

    candidate = hashlib.pbkdf2_hmac(
        _PBKDF2_ALGORITHM,
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(candidate, expected)


def generate_session_token() -> str:
    """Generate a high-entropy opaque session token."""
    return secrets.token_urlsafe(32)


def hash_session_token(raw_token: str) -> str:
    """Hash an opaque session token using SHA-256 for server-side storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def build_session_cookie_kwargs(settings: object) -> dict[str, object]:
    """Return consistent cookie attributes for setting and deleting session cookies."""
    kwargs: dict[str, object] = {
        "key": settings.session_cookie_name,
        "path": settings.cookie_path,
        "httponly": True,
        "secure": settings.effective_cookie_secure,
        "samesite": settings.cookie_samesite,
    }
    if settings.cookie_domain:
        kwargs["domain"] = settings.cookie_domain
    return kwargs


def set_session_cookie(response: object, raw_token: str, settings: object) -> None:
    """Set the session cookie with secure attributes."""
    kwargs = build_session_cookie_kwargs(settings)
    max_age = int(settings.session_ttl.total_seconds())
    response.set_cookie(value=raw_token, max_age=max_age, **kwargs)


def delete_session_cookie(response: object, settings: object) -> None:
    """Delete the session cookie using matching security attributes."""
    kwargs = build_session_cookie_kwargs(settings)
    response.delete_cookie(**kwargs)
