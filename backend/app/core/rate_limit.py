"""Bounded, thread-safe sliding-window rate limiter for sensitive API endpoints."""

from __future__ import annotations

import logging
import math
import threading
import time
from collections import OrderedDict, deque
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import HTTPException, Request, status

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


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
    "order_proof_imagekit_auth": RateLimitPolicy(
        scope="order_proof_imagekit_auth",
        max_requests=10,
        window_seconds=60,
    ),
    "order_payment_proof": RateLimitPolicy(
        scope="order_payment_proof",
        max_requests=10,
        window_seconds=60,
    ),
    "contact": RateLimitPolicy(scope="contact", max_requests=5, window_seconds=60),
}


class SlidingWindowRateLimiter:
    """Thread-safe, bounded in-memory sliding-window rate limiter."""

    def __init__(
        self,
        *,
        max_buckets: int = 10_000,
        time_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_buckets = max(1, max_buckets)
        self._time_fn = time_fn
        self._buckets: OrderedDict[tuple[str, str], deque[float]] = OrderedDict()
        self._lock = threading.Lock()

    def clear(self) -> None:
        """Reset all tracked rate-limit buckets."""
        with self._lock:
            self._buckets.clear()

    def check(self, scope: str, client_key: str, policy: RateLimitPolicy) -> tuple[bool, int]:
        """Record a request attempt and return (allowed, retry_after_seconds)."""
        now = self._time_fn()
        cutoff = now - policy.window_seconds
        bucket_key = (scope, client_key)

        with self._lock:
            bucket = self._buckets.get(bucket_key)
            if bucket is None:
                if len(self._buckets) >= self._max_buckets:
                    # Evict least-recently-used bucket to keep memory strictly bounded.
                    self._buckets.popitem(last=False)
                bucket = deque()
                self._buckets[bucket_key] = bucket
            else:
                self._buckets.move_to_end(bucket_key)

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= policy.max_requests:
                retry_after = max(1, math.ceil(bucket[0] + policy.window_seconds - now))
                return False, retry_after

            bucket.append(now)
            return True, 0


# Single-process in-memory limiter for MVP deployment; replace with Redis-backed
# shared storage before horizontal scaling across multiple workers or instances.
rate_limiter = SlidingWindowRateLimiter()


def extract_client_ip(request: Request, settings: Settings | None = None) -> str:
    """Extract client IP, honoring X-Forwarded-For only from configured trusted proxies."""
    peer_ip = request.client.host.strip() if request.client and request.client.host else ""
    if not peer_ip:
        return "unknown"

    active_settings = settings if settings is not None else get_settings()
    trusted_proxies = {ip.strip() for ip in active_settings.trusted_proxy_ips if ip.strip()}

    if peer_ip in trusted_proxies:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            # Walk right-to-left skipping known trusted proxy hops so a client cannot
            # spoof the leftmost entry; use the rightmost untrusted hop as client IP.
            hops = [hop.strip() for hop in forwarded.split(",") if hop.strip()]
            for hop in reversed(hops):
                if hop not in trusted_proxies:
                    return hop
            if hops:
                return hops[0]

    return peer_ip


def enforce_rate_limit(request: Request, scope: str) -> None:
    """Enforce the configured rate limit for `scope` or raise HTTP 429."""
    policy = RATE_LIMIT_POLICIES.get(scope)
    if policy is None:
        logger.error("Missing rate-limit policy for scope=%s; failing closed.", scope)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Rate limit configuration unavailable.",
        )

    client_ip = extract_client_ip(request)
    allowed, retry_after = rate_limiter.check(scope, client_ip, policy)
    if not allowed:
        logger.warning(
            "Security rate limit exceeded: scope=%s path=%s retry_after=%s",
            scope,
            request.url.path,
            retry_after,
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded for {scope}. Try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )
