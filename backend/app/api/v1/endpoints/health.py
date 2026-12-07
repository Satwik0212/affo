"""Health check endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.dependencies.health import require_database_readiness
from app.schemas.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    """Return service health and active backend mode."""
    return HealthResponse(status="ok", mode="api")


@router.get("/health/ready")
async def get_readiness(
    readiness: Annotated[dict[str, str], Depends(require_database_readiness)],
) -> dict[str, str]:
    """Return service readiness after verifying PostgreSQL connectivity."""
    return readiness
