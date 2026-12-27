"""Runnable worker to expire stale pending-payment orders, inventory reservations, and slot holds.

Usage:
    python -m workers.reservation_expiry --once
    python -m workers.reservation_expiry --interval 60
"""

from __future__ import annotations

import argparse
import logging
import time
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import get_session_factory
from app.services.orders import expire_stale_reservations as expire_stale_order_reservations

logger = logging.getLogger(__name__)


def expire_stale_reservations(
    session: Session,
    *,
    now: datetime | None = None,
    limit: int = 100,
) -> int:
    """Expire stale pending-payment orders and release inventory and delivery-slot holds.

    Delegates to ``app.services.orders.expire_stale_reservations`` so that order
    status, payment attempts, inventory reservations, and delivery-slot capacity
    stay consistent and idempotent under row-level locking.
    """
    return expire_stale_order_reservations(
        session,
        now=now,
        fail_pending_orders=True,
        limit=limit,
    )


def run_once(*, now: datetime | None = None) -> int:
    """Execute a single reservation-expiry pass in a database transaction."""
    with get_session_factory()() as session:
        expired_count = expire_stale_reservations(session, now=now)
        session.commit()
    logger.info("Reservation expiry pass completed: expired_count=%d", expired_count)
    return expired_count


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for reservation-expiry worker."""
    parser = argparse.ArgumentParser(description="Expire stale inventory reservations.")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run a single expiry pass and exit.",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Polling interval in seconds when running continuously (default: 60).",
    )
    args = parser.parse_args(argv)

    settings = get_settings()
    configure_logging(settings.log_level)

    if args.once:
        run_once()
        return 0

    interval = max(1, args.interval)
    logger.info("Starting reservation expiry worker loop with interval=%ds", interval)
    try:
        while True:
            run_once()
            time.sleep(interval)
    except KeyboardInterrupt:
        logger.info("Reservation expiry worker stopped by interrupt.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
