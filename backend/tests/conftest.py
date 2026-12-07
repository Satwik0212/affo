"""Shared pytest fixtures for backend test isolation."""

from collections.abc import Generator

import pytest

from app.core.rate_limit import rate_limiter


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> Generator[None, None, None]:
    """Reset the in-memory rate limiter around each test to prevent cross-test pollution."""
    rate_limiter.clear()
    yield
    rate_limiter.clear()
