"""Saved delivery address CRUD endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.address import AddressDto, CreateAddressPayload, UpdateAddressPayload
from app.services import profile as profile_service

router = APIRouter(prefix="/addresses", tags=["addresses"])


@router.get("", response_model=list[AddressDto])
def list_addresses(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[AddressDto]:
    """List saved addresses belonging to the current user."""
    return profile_service.list_addresses(db, current_user)


@router.post("", response_model=AddressDto, status_code=status.HTTP_201_CREATED)
def create_address(
    payload: CreateAddressPayload,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AddressDto:
    """Create a saved delivery address for the current user."""
    return profile_service.create_address(db, current_user, payload)


@router.patch("/{address_id}", response_model=AddressDto)
def update_address(
    address_id: str,
    payload: UpdateAddressPayload,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AddressDto:
    """Update a saved address owned by the current user."""
    return profile_service.update_address(db, current_user, address_id, payload)


@router.delete("/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(
    address_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    """Delete a saved address owned by the current user."""
    profile_service.delete_address(db, current_user, address_id)
