"""SQLAlchemy declarative base and shared constraint/index naming conventions.

Naming rules:
- ``ix`` / ``uq`` / ``fk`` use ``%(column_0_N_name)s`` so composite constraints
  sharing a leading column generate distinct, collision-free names.
- ``ck`` uses ``ck_%(table_name)s_%(constraint_name)s``; every ``CheckConstraint``
  must specify an explicit ``name="..."`` parameter.
"""

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
