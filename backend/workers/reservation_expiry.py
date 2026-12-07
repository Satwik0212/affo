"""Runnable worker to expire stale inventory reservations and release reserved stock.

Usage:
    python -m workers.reservation_expiry --once
    python -m workers.reservation_expiry --interval 60
"""

from __future__ import annotations

import argparse
import logging
import time
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import get_session_factory
from app.models.inventory import InventoryBalance
from app.models.inventory_reservation import InventoryReservation

logger = logging.getLogger(__name__)


def expire_stale_reservations(session: Session, *, now: datetime | None = None) -> int:
    """Mark expired active reservations as 'expired' and release their reserved stock.

    Returns the number of reservations expired.
    """
    current_time = now or datetime.now(UTC)
    stmt = (
        select(InventoryReservation)
        .where(
            InventoryReservation.status == "active",
            InventoryReservation.expires_at <= current_time,
        )
        .with_for_update(skip_locked=True)
    )
    stale_reservations = list(session.execute(stmt).scalars().all())
    if not stale_reservations:
        return 0

    for reservation in stale_reservations:
        balance = session.execute(
            select(InventoryBalance)
            .where(InventoryBalance.variant_id == reservation.variant_id)
            .with_for_update()
        ).scalar_one_or_none()
        if balance is not None:
            balance.reserved = max(0, balance.reserved - reservation.quantity)
        reservation.status = "expired"

    session.flush()
    return len(stale_reservations)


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
