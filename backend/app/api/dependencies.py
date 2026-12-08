"""FastAPI authentication and authorization dependencies."""

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AuthorizationError
from app.db.session import get_db
from app.models.user import User
from app.services import auth as auth_service


def get_current_user(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Resolve the authenticated user from the HttpOnly session cookie."""
    settings = get_settings()
    raw_token = request.cookies.get(settings.session_cookie_name)
    return auth_service.authenticate_session_token(db, raw_token)


def require_admin(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Ensure the authenticated user is active and has the admin role."""
    if current_user.status != "active" or current_user.role != "admin":
        raise AuthorizationError("Admin access required.")
    return current_user
