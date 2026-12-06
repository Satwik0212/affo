"""Authenticated user profile and account deletion endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import AuthCustomer
from app.schemas.profile import DeletionRequestResponse, UpdateProfileRequest
from app.services import profile as profile_service

router = APIRouter(prefix="/me", tags=["profile"])


@router.get("", response_model=AuthCustomer)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> AuthCustomer:
    """Return the authenticated user's profile."""
    return profile_service.get_profile(current_user)


@router.patch("", response_model=AuthCustomer)
async def update_me(
    payload: UpdateProfileRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AuthCustomer:
    """Update the authenticated user's profile."""
    return await profile_service.update_profile(db, current_user, payload)


@router.post("/deletion-requests", response_model=DeletionRequestResponse)
async def request_deletion(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> DeletionRequestResponse:
    """Submit or fetch a pending account deletion request."""
    return await profile_service.request_account_deletion(db, current_user)
