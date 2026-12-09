"""DEVELOPER-ONLY non-production catalogue seed script for local development.

This script seeds only sample catalogue categories, products, variants, and
inventory balances for local testing. It NEVER seeds customers, orders,
payments, reviews, wallet balances, or referrals, and refuses to run when
APP_ENV=production.
"""

from __future__ import annotations

import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_session_factory
from app.models.category import Category
from app.models.inventory import InventoryBalance
from app.models.product import Product
from app.models.product_variant import ProductVariant

_DEV_CATALOGUE = [
    {
        "category_name": "Fresh Vegetables",
        "category_slug": "dev-fresh-vegetables",
        "product_name": "Dev Organic Tomatoes",
        "product_slug": "dev-organic-tomatoes",
        "sku": "DEV-TOM-500G",
        "label": "500 g",
        "unit": "500 g",
        "price_minor": 6500,
        "on_hand": 25,
    },
    {
        "category_name": "Farm Dairy & Ghee",
        "category_slug": "dev-farm-dairy-ghee",
        "product_name": "Dev A2 Bilona Ghee",
        "product_slug": "dev-a2-bilona-ghee",
        "sku": "DEV-GHEE-500ML",
        "label": "500 ml",
        "unit": "500 ml",
        "price_minor": 92000,
        "on_hand": 12,
    },
]


def seed_dev_catalogue(session: Session) -> int:
    """Idempotently seed non-production developer catalogue records."""
    created_count = 0
    for item in _DEV_CATALOGUE:
        category = session.scalar(
            select(Category).where(Category.slug == item["category_slug"])
        )
        if category is None:
            category = Category(
                name=item["category_name"],
                slug=item["category_slug"],
                is_active=True,
            )
            session.add(category)
            session.flush()

        product = session.scalar(
            select(Product).where(Product.slug == item["product_slug"])
        )
        if product is None:
            product = Product(
                category_id=category.id,
                name=item["product_name"],
                slug=item["product_slug"],
                description="Developer-only non-production sample item.",
                status="active",
                is_featured=True,
            )
            session.add(product)
            session.flush()

        variant = session.scalar(
            select(ProductVariant).where(ProductVariant.sku == item["sku"])
        )
        if variant is None:
            variant = ProductVariant(
                product_id=product.id,
                sku=item["sku"],
                label=item["label"],
                unit=item["unit"],
                price_minor=item["price_minor"],
                is_active=True,
            )
            session.add(variant)
            session.flush()
            session.add(
                InventoryBalance(
                    variant_id=variant.id,
                    on_hand=item["on_hand"],
                    reserved=0,
                )
            )
            created_count += 1

    session.commit()
    return created_count


def main() -> int:
    """CLI entrypoint for developer-only local catalogue seeding."""
    settings = get_settings()
    if settings.is_production:
        print(
            "Error: seed_demo_data.py is developer-only and cannot run when APP_ENV=production.",
            file=sys.stderr,
        )
        return 1

    with get_session_factory()() as session:
        created = seed_dev_catalogue(session)
    print(f"Developer catalogue seed complete: {created} new variant(s) created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
