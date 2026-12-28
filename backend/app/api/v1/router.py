"""API v1 router."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    addresses,
    admin_audit,
    admin_categories,
    admin_customers,
    admin_delivery,
    admin_exports,
    admin_inventory,
    admin_media,
    admin_notifications,
    admin_orders,
    admin_products,
    admin_reports,
    admin_settings,
    auth,
    cart,
    categories,
    checkout,
    health,
    notifications,
    orders,
    products,
    profile,
    serviceability,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(categories.router)
api_v1_router.include_router(products.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(profile.router)
api_v1_router.include_router(addresses.router)
api_v1_router.include_router(cart.router)
api_v1_router.include_router(checkout.router)
api_v1_router.include_router(orders.router)
api_v1_router.include_router(admin_categories.router)
api_v1_router.include_router(admin_products.router)
api_v1_router.include_router(admin_inventory.router)
api_v1_router.include_router(admin_orders.router)
api_v1_router.include_router(admin_customers.router)
api_v1_router.include_router(admin_reports.router)
api_v1_router.include_router(admin_audit.router)
api_v1_router.include_router(admin_notifications.router)
api_v1_router.include_router(notifications.router)
api_v1_router.include_router(serviceability.router)
api_v1_router.include_router(admin_delivery.router)
api_v1_router.include_router(admin_exports.router)
api_v1_router.include_router(admin_media.router)
api_v1_router.include_router(admin_settings.router)
