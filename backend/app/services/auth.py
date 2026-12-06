"""Authentication and session lifecycle services."""

from datetime import UTC, datetime
from typing import Literal, cast

from sqlalchemy import func, or_, select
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
    phone = payload.phone.strip()
    email = payload.email.strip().lower() if payload.email and payload.email.strip() else None

    if not name:
        raise ValidationDomainError(
            "Name is required.",
            fields=[{"field": "name", "message": "Name cannot be blank."}],
        )
    if not phone:
        raise ValidationDomainError(
            "Phone is required.",
            fields=[{"field": "phone", "message": "Phone cannot be blank."}],
        )

    filters = [User.phone == phone]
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
    session.add(user)
    session.flush()
    session.refresh(user)

    raw_token = _create_user_session(session, user)
    session.commit()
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

    stmt = select(User).where(
        or_(
            User.phone == identifier,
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
