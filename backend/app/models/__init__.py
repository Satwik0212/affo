"""ORM model registry for Alembic metadata discovery."""

from app.db.base import Base
from app.models.address import Address
from app.models.cart import Cart, CartItem
from app.models.category import Category
from app.models.deletion_request import DeletionRequest
from app.models.inventory import InventoryBalance
from app.models.inventory_movement import InventoryMovement
from app.models.product import Product
from app.models.product_media import ProductMedia
from app.models.product_variant import ProductVariant
from app.models.user import User
from app.models.user_session import UserSession

__all__ = [
    "Base",
    "Category",
    "Product",
    "ProductVariant",
    "ProductMedia",
    "User",
    "Address",
    "UserSession",
    "DeletionRequest",
    "Cart",
    "CartItem",
    "InventoryBalance",
    "InventoryMovement",
]
