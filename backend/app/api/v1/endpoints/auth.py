"""Authentication endpoints with HttpOnly opaque session cookies."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import delete_session_cookie, set_session_cookie
from app.db.session import get_db
from app.dependencies.security import (
    rate_limit_login,
    rate_limit_register,
    require_csrf_origin,
)
from app.schemas.auth import AuthCustomer, LoginRequest, RegisterRequest
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=AuthCustomer,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_register)],
)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> AuthCustomer:
    """Register a new customer account and issue an HttpOnly session cookie."""
    customer, raw_token = auth_service.register_user(db, payload)
    set_session_cookie(response, raw_token, get_settings())
    return customer


@router.post(
    "/login",
    response_model=AuthCustomer,
    dependencies=[Depends(rate_limit_login)],
)
def login(
    payload: LoginRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> AuthCustomer:
    """Authenticate an existing customer or admin and issue an HttpOnly session cookie."""
    customer, raw_token = auth_service.login_user(db, payload)
    set_session_cookie(response, raw_token, get_settings())
    return customer


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf_origin)],
)
def logout(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> None:
    """Revoke the active session token and clear the session cookie."""
    settings = get_settings()
    raw_token = request.cookies.get(settings.session_cookie_name)
    auth_service.logout_session(db, raw_token)
    delete_session_cookie(response, settings)
