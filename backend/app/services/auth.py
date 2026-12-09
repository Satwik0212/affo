"""Authentication and session lifecycle services."""

import re
from datetime import UTC, datetime
from typing import Literal, cast

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.errors import AuthorizationError, ConflictError, ValidationDomainError
from app.core.security import (
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)
from app.models.user import User
from app.models.user_session import UserSession
from app.schemas.auth import AuthCustomer, LoginRequest, RegisterRequest

_PHONE_STRIP_RE = re.compile(r"[\s\-().]+")
_E164_DIGITS_RE = re.compile(r"^\+[1-9][0-9]{7,14}$")


def normalize_phone(raw_phone: str) -> str:
    """Normalize a phone number to canonical E.164-like form (+91XXXXXXXXXX for Indian 10-digit)."""
    compact = _PHONE_STRIP_RE.sub("", raw_phone.strip())
    if not compact:
        raise ValidationDomainError(
            "Phone is required.",
            fields=[{"field": "phone", "message": "Phone cannot be blank."}],
        )

    if compact.startswith("00"):
        compact = f"+{compact[2:]}"

    if compact.startswith("+"):
        digits = compact[1:]
        if not digits.isdigit():
            raise ValidationDomainError(
                "Invalid phone number.",
                fields=[{"field": "phone", "message": "Phone must contain digits only."}],
            )
        normalized = f"+{digits}"
    else:
        if not compact.isdigit():
            raise ValidationDomainError(
                "Invalid phone number.",
                fields=[{"field": "phone", "message": "Phone must contain digits only."}],
            )
        if len(compact) == 10:
            normalized = f"+91{compact}"
        elif len(compact) == 11 and compact.startswith("0"):
            normalized = f"+91{compact[1:]}"
        elif len(compact) == 12 and compact.startswith("91"):
            normalized = f"+{compact}"
        else:
            normalized = f"+{compact}"

    if not _E164_DIGITS_RE.match(normalized):
        raise ValidationDomainError(
            "Invalid phone number.",
            fields=[{"field": "phone", "message": "Phone must have 8 to 15 digits."}],
        )
    return normalized


def _normalize_phone_candidates(identifier: str) -> list[str]:
    """Return candidate phone strings for login lookup without raising on email identifiers."""
    stripped = identifier.strip()
    candidates = [stripped]
    if "@" not in stripped:
        try:
            normalized = normalize_phone(stripped)
            if normalized not in candidates:
                candidates.append(normalized)
        except ValidationDomainError:
            pass
    return candidates


def to_auth_customer(user: User) -> AuthCustomer:
    """Map a User ORM instance to the AuthCustomer DTO."""
    role = cast(Literal["customer", "admin"], user.role)
    return AuthCustomer(
        id=str(user.id),
        name=user.name,
        email=user.email,
        phone=user.phone,
        role=role,
        created_at=user.created_at,
    )


def _create_user_session(session: Session, user: User) -> str:
    raw_token = generate_session_token()
    settings = get_settings()
    user_session = UserSession(
        user_id=user.id,
        token_hash=hash_session_token(raw_token),
        expires_at=datetime.now(UTC) + settings.session_ttl,
    )
    session.add(user_session)
    session.flush()
    return raw_token


def register_user(
    session: Session,
    payload: RegisterRequest,
) -> tuple[AuthCustomer, str]:
    """Register a new customer user and issue an opaque session token."""
    name = payload.name.strip()
    if not name:
        raise ValidationDomainError(
            "Name is required.",
            fields=[{"field": "name", "message": "Name cannot be blank."}],
        )

    phone = normalize_phone(payload.phone)
    email = payload.email.strip().lower() if payload.email and payload.email.strip() else None

    if not payload.password or not payload.password.strip():
        raise ValidationDomainError(
            "Password is required.",
            fields=[{"field": "password", "message": "Password cannot be blank."}],
        )

    phone_candidates = [phone]
    raw_phone_stripped = payload.phone.strip()
    if raw_phone_stripped and raw_phone_stripped not in phone_candidates:
        phone_candidates.append(raw_phone_stripped)

    filters = [User.phone.in_(phone_candidates)]
    if email is not None:
        filters.append(func.lower(User.email) == email)

    existing_stmt = select(User.id).where(or_(*filters))
    existing = session.scalar(existing_stmt)
    if existing is not None:
        raise ConflictError("An account with this phone or email already exists.")

    user = User(
        name=name,
        phone=phone,
        email=email,
        password_hash=hash_password(payload.password),
        role="customer",
        status="active",
    )
    try:
        session.add(user)
        session.flush()
        session.refresh(user)
        raw_token = _create_user_session(session, user)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError("An account with this phone or email already exists.") from exc

    return to_auth_customer(user), raw_token


def login_user(
    session: Session,
    payload: LoginRequest,
) -> tuple[AuthCustomer, str]:
    """Authenticate by phone or email and issue a new opaque session token."""
    identifier = payload.identifier.strip()
    if not identifier:
        raise AuthorizationError(
            "Invalid credentials.",
            code="invalid_credentials",
            status_code=401,
        )

    phone_candidates = _normalize_phone_candidates(identifier)
    stmt = select(User).where(
        or_(
            User.phone.in_(phone_candidates),
            func.lower(User.email) == identifier.lower(),
        )
    )
    user = session.scalar(stmt)
    if (
        user is None
        or user.status != "active"
        or not verify_password(payload.password, user.password_hash)
    ):
        raise AuthorizationError(
            "Invalid credentials.",
            code="invalid_credentials",
            status_code=401,
        )

    raw_token = _create_user_session(session, user)
    session.commit()
    return to_auth_customer(user), raw_token


def logout_session(session: Session, raw_token: str | None) -> None:
    """Revoke the current session token if present."""
    if not raw_token:
        return
    token_hash = hash_session_token(raw_token)
    stmt = select(UserSession).where(
        UserSession.token_hash == token_hash,
        UserSession.revoked_at.is_(None),
    )
    record = session.scalar(stmt)
    if record is not None:
        record.revoked_at = datetime.now(UTC)
        session.commit()


def authenticate_session_token(session: Session, raw_token: str | None) -> User:
    """Validate an opaque session token and return the active User or raise 401."""
    if not raw_token:
        raise AuthorizationError(
            "Authentication required.",
            code="unauthorized",
            status_code=401,
        )

    token_hash = hash_session_token(raw_token)
    now = datetime.now(UTC)
    stmt = (
        select(UserSession)
        .where(
            UserSession.token_hash == token_hash,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
        )
        .options(selectinload(UserSession.user))
    )
    user_session = session.scalar(stmt)
    if user_session is None or user_session.user.status != "active":
        raise AuthorizationError(
            "Authentication required.",
            code="unauthorized",
            status_code=401,
        )
    return user_session.user
