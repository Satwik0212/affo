"""Database readiness and health check utilities."""

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


def check_database_readiness(session: Session) -> dict[str, str]:
    """Verify PostgreSQL connectivity by executing SELECT 1.

    Raises RuntimeError if the database is unreachable.
    """
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise RuntimeError("Database readiness check failed.") from exc
    return {"status": "ok", "database": "ok"}
