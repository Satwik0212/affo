"""ORM model registry for Alembic metadata discovery."""

from app.db.base import Base
from app.models.category import Category
from app.models.product import Product
from app.models.product_media import ProductMedia
from app.models.product_variant import ProductVariant

__all__ = ["Base", "Category", "Product", "ProductVariant", "ProductMedia"]
