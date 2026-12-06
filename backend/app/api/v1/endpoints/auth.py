"""Authentication endpoints with HttpOnly opaque session cookies."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db
from app.schemas.auth import AuthCustomer, LoginRequest, RegisterRequest
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookie(response: Response, raw_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        httponly=True,
        samesite="lax",
        secure=settings.app_env == "production",
        max_age=int(settings.session_ttl.total_seconds()),
        path="/",
    )


@router.post("/register", response_model=AuthCustomer, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AuthCustomer:
    """Register a new customer account and issue an HttpOnly session cookie."""
    customer, raw_token = await auth_service.register_user(db, payload)
    _set_session_cookie(response, raw_token)
    return customer


@router.post("/login", response_model=AuthCustomer)
async def login(
    payload: LoginRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AuthCustomer:
    """Authenticate an existing customer or admin and issue an HttpOnly session cookie."""
    customer, raw_token = await auth_service.login_user(db, payload)
    _set_session_cookie(response, raw_token)
    return customer


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Revoke the active session token and clear the session cookie."""
    settings = get_settings()
    raw_token = request.cookies.get(settings.session_cookie_name)
    await auth_service.logout_session(db, raw_token)
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        samesite="lax",
    )
