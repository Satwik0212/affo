"""API v1 router."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    addresses,
    auth,
    cart,
    categories,
    checkout,
    health,
    orders,
    products,
    profile,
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
