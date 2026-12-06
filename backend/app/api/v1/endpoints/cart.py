"""Shopping cart endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.cart import CartItemUpsertRequest, CartResponse
from app.services import cart as cart_service

router = APIRouter(prefix="/cart", tags=["cart"])


@router.get("", response_model=CartResponse)
def get_cart(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CartResponse:
    """Return the authenticated customer's persistent shopping cart."""
    return cart_service.get_cart(db, current_user)


@router.put("/items/{variant_id}", response_model=CartResponse)
def upsert_cart_item(
    variant_id: str,
    payload: CartItemUpsertRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CartResponse:
    """Idempotently set the quantity for a variant in the customer's cart."""
    return cart_service.upsert_cart_item(db, current_user, variant_id, payload.quantity)


@router.delete("/items/{variant_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_cart_item(
    variant_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    """Idempotently remove a variant line from the customer's cart."""
    cart_service.remove_cart_item(db, current_user, variant_id)
