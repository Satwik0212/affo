"""In-memory sliding-window rate limiter for sensitive API endpoints."""

import math
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass

from fastapi import HTTPException, Request, status


@dataclass(frozen=True, slots=True)
class RateLimitPolicy:
    """Rate limit threshold for a named endpoint scope."""

    scope: str
    max_requests: int
    window_seconds: int


RATE_LIMIT_POLICIES: dict[str, RateLimitPolicy] = {
    "login": RateLimitPolicy(scope="login", max_requests=10, window_seconds=60),
    "register": RateLimitPolicy(scope="register", max_requests=5, window_seconds=60),
    "checkout_quote": RateLimitPolicy(scope="checkout_quote", max_requests=30, window_seconds=60),
    "orders": RateLimitPolicy(scope="orders", max_requests=20, window_seconds=60),
    "contact": RateLimitPolicy(scope="contact", max_requests=5, window_seconds=60),
}


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter."""

    def __init__(self) -> None:
        self._buckets: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def clear(self) -> None:
        """Reset all tracked rate-limit buckets."""
        with self._lock:
            self._buckets.clear()

    def check(self, scope: str, client_key: str, policy: RateLimitPolicy) -> tuple[bool, int]:
        """Record a request attempt and return (allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - policy.window_seconds
        bucket_key = (scope, client_key)

        with self._lock:
            bucket = self._buckets[bucket_key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= policy.max_requests:
                retry_after = max(1, math.ceil(bucket[0] + policy.window_seconds - now))
                return False, retry_after

            bucket.append(now)
            return True, 0


rate_limiter = SlidingWindowRateLimiter()


def extract_client_ip(request: Request) -> str:
    """Extract client IP address from X-Forwarded-For or socket client."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first_ip = forwarded.split(",", 1)[0].strip()
        if first_ip:
            return first_ip
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def enforce_rate_limit(request: Request, scope: str) -> None:
    """Enforce the configured rate limit for `scope` or raise HTTP 429."""
    policy = RATE_LIMIT_POLICIES[scope]
    client_ip = extract_client_ip(request)
    allowed, retry_after = rate_limiter.check(scope, client_ip, policy)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded for {scope}. Try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )
