"""API v1 router."""

from fastapi import APIRouter

from app.api.v1.endpoints import categories, health, products

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(categories.router)
api_v1_router.include_router(products.router)
