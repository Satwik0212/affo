"""Admin analytics date-range and reporting service."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterator
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.core.errors import ValidationDomainError
from app.repositories import reports as reports_repo
from app.schemas.admin import (
    AdminAnalyticsBreakdownsResponse,
    AdminReportSummary,
    AdminRevenueTrendsResponse,
)

IST = ZoneInfo("Asia/Kolkata")
DEFAULT_LOOKBACK_DAYS = 30
MAX_CSV_EXPORT_ROWS = 5000
_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: object) -> str:
    """Escape spreadsheet formula prefixes to prevent CSV formula injection."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in _CSV_FORMULA_PREFIXES:
        return f"'{text}"
    return text


def resolve_ist_date_range(
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    all_time: bool = False,
    now: datetime | None = None,
) -> tuple[datetime | None, datetime | None, date | None, date | None]:
    """Resolve inclusive-start, exclusive-end Asia/Kolkata boundaries.

    Defaults to the last 30 calendar days in Asia/Kolkata when neither
    ``all_time`` nor explicit dates are provided.
    """
    if all_time and (start_date is not None or end_date is not None):
        raise ValidationDomainError(
            "Cannot combine all_time=true with start_date or end_date.",
            fields=[{"field": "all_time", "message": "Must be false when dates are specified."}],
        )

    if all_time:
        return None, None, None, None

    if start_date is None and end_date is None:
        ref_now = now or datetime.now(UTC)
        today_ist = ref_now.astimezone(IST).date()
        resolved_end = today_ist
        resolved_start = today_ist - timedelta(days=DEFAULT_LOOKBACK_DAYS - 1)
    else:
        resolved_start = start_date or end_date
        resolved_end = end_date or start_date

    assert resolved_start is not None and resolved_end is not None
    if resolved_start > resolved_end:
        raise ValidationDomainError(
            "start_date cannot be after end_date.",
            fields=[{"field": "start_date", "message": "Must be on or before end_date."}],
        )

    start_dt = datetime.combine(resolved_start, time.min, tzinfo=IST)
    end_dt_exclusive = datetime.combine(resolved_end + timedelta(days=1), time.min, tzinfo=IST)
    return start_dt, end_dt_exclusive, resolved_start, resolved_end


def get_summary(
    session: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    all_time: bool = False,
    now: datetime | None = None,
) -> AdminReportSummary:
    """Return IST date-filtered summary KPIs."""
    start_dt, end_dt_exclusive, resolved_start, resolved_end = resolve_ist_date_range(
        start_date=start_date,
        end_date=end_date,
        all_time=all_time,
        now=now,
    )
    return reports_repo.get_summary_metrics(
        session,
        start_dt=start_dt,
        end_dt_exclusive=end_dt_exclusive,
        start_date=resolved_start,
        end_date=resolved_end,
        all_time=all_time,
    )


def get_trends(
    session: Session,
    *,
    granularity: Literal["daily", "weekly", "monthly"] = "daily",
    start_date: date | None = None,
    end_date: date | None = None,
    all_time: bool = False,
    now: datetime | None = None,
) -> AdminRevenueTrendsResponse:
    """Return IST-bucketed revenue and order count trends."""
    start_dt, end_dt_exclusive, resolved_start, resolved_end = resolve_ist_date_range(
        start_date=start_date,
        end_date=end_date,
        all_time=all_time,
        now=now,
    )
    points = reports_repo.get_revenue_trends(
        session,
        granularity=granularity,
        start_dt=start_dt,
        end_dt_exclusive=end_dt_exclusive,
    )
    return AdminRevenueTrendsResponse(
        granularity=granularity,
        timezone="Asia/Kolkata",
        start_date=resolved_start,
        end_date=resolved_end,
        all_time=all_time,
        refunds_represented=False,
        points=points,
    )


def get_breakdowns(
    session: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    all_time: bool = False,
    limit: int = 10,
    now: datetime | None = None,
) -> AdminAnalyticsBreakdownsResponse:
    """Return top-product, category, and order-status breakdowns."""
    start_dt, end_dt_exclusive, resolved_start, resolved_end = resolve_ist_date_range(
        start_date=start_date,
        end_date=end_date,
        all_time=all_time,
        now=now,
    )
    return AdminAnalyticsBreakdownsResponse(
        timezone="Asia/Kolkata",
        start_date=resolved_start,
        end_date=resolved_end,
        all_time=all_time,
        top_products=reports_repo.get_top_products(
            session,
            start_dt=start_dt,
            end_dt_exclusive=end_dt_exclusive,
            limit=limit,
        ),
        categories=reports_repo.get_category_breakdown(
            session,
            start_dt=start_dt,
            end_dt_exclusive=end_dt_exclusive,
        ),
        order_statuses=reports_repo.get_order_status_breakdown(
            session,
            start_dt=start_dt,
            end_dt_exclusive=end_dt_exclusive,
        ),
    )


def prepare_orders_csv_stream(
    session: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    all_time: bool = False,
    max_rows: int | None = None,
    now: datetime | None = None,
) -> Iterator[str]:
    """Validate bounded CSV export size and stream escaped CSV rows."""
    effective_max_rows = MAX_CSV_EXPORT_ROWS if max_rows is None else max_rows
    start_dt, end_dt_exclusive, _, _ = resolve_ist_date_range(
        start_date=start_date,
        end_date=end_date,
        all_time=all_time,
        now=now,
    )
    total_matching = reports_repo.count_orders_for_csv(
        session,
        start_dt=start_dt,
        end_dt_exclusive=end_dt_exclusive,
    )
    if total_matching > effective_max_rows:
        raise ValidationDomainError(
            f"CSV export exceeds maximum limit of {effective_max_rows} rows "
            f"({total_matching} matched). Please narrow the date range.",
            fields=[
                {
                    "field": "start_date",
                    "message": f"Export cannot exceed {effective_max_rows} rows.",
                }
            ],
        )

    def _row_stream() -> Iterator[str]:
        row_buf = io.StringIO()
        writer = csv.writer(row_buf)
        writer.writerow(
            [
                "id",
                "order_number",
                "status",
                "payment_status",
                "total_minor",
                "currency",
                "created_at",
            ]
        )
        yield row_buf.getvalue()
        row_buf.seek(0)
        row_buf.truncate(0)

        for order in reports_repo.iter_orders_for_csv(
            session,
            start_dt=start_dt,
            end_dt_exclusive=end_dt_exclusive,
            max_rows=effective_max_rows,
        ):
            writer.writerow(
                [
                    sanitize_csv_cell(order.id),
                    sanitize_csv_cell(order.order_number),
                    sanitize_csv_cell(order.status),
                    sanitize_csv_cell(order.payment_status),
                    order.total_minor,
                    sanitize_csv_cell(order.currency),
                    sanitize_csv_cell(order.created_at.isoformat()),
                ]
            )
            yield row_buf.getvalue()
            row_buf.seek(0)
            row_buf.truncate(0)

    return _row_stream()
