"""FastAPI dependency for PostgreSQL readiness checks."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.health import check_database_readiness
from app.db.session import get_db


def require_database_readiness(
    session: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    """Verify PostgreSQL connectivity or raise HTTP 503 Service Unavailable."""
    try:
        return check_database_readiness(session)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable.",
        ) from exc
