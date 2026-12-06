"""Pytest fixtures for database foundation tests."""

import pytest

from app.core.config import get_settings
from app.db.session import dispose_engine


@pytest.fixture(autouse=True)
def _reset_db_caches():
    """Ensure cached settings and engine are clean before and after each test."""
    get_settings.cache_clear()
    dispose_engine()
    yield
    dispose_engine()
    get_settings.cache_clear()
