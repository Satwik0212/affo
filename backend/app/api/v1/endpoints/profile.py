"""Authenticated user profile and account deletion endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import AuthCustomer
from app.schemas.profile import DeletionRequestResponse, UpdateProfileRequest
from app.services import profile as profile_service

router = APIRouter(prefix="/me", tags=["profile"])


@router.get("", response_model=AuthCustomer)
def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> AuthCustomer:
    """Return the authenticated user's profile."""
    return profile_service.get_profile(current_user)


@router.patch("", response_model=AuthCustomer)
def update_me(
    payload: UpdateProfileRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AuthCustomer:
    """Update the authenticated user's profile."""
    return profile_service.update_profile(db, current_user, payload)


@router.get("/deletion-requests", response_model=list[DeletionRequestResponse])
def list_deletion_requests(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[DeletionRequestResponse]:
    """List account deletion requests belonging to the authenticated user."""
    return profile_service.list_account_deletion_requests(db, current_user)


@router.get("/deletion-requests/{request_id}", response_model=DeletionRequestResponse)
def get_deletion_request(
    request_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DeletionRequestResponse:
    """Return a single account deletion request owned by the authenticated user."""
    return profile_service.get_account_deletion_request(db, current_user, request_id)


@router.post("/deletion-requests", response_model=DeletionRequestResponse)
def request_deletion(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DeletionRequestResponse:
    """Submit or fetch a pending account deletion request."""
    return profile_service.request_account_deletion(db, current_user)
