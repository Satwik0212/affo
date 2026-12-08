"""Admin analytics summary, trends, breakdowns, and CSV export endpoints."""

import csv
import io
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.models.user import User
from app.repositories import reports as reports_repo
from app.schemas.admin import (
    AdminAnalyticsBreakdownsResponse,
    AdminReportSummary,
    AdminRevenueTrendsResponse,
)
from app.services import reports as reports_service

router = APIRouter(prefix="/admin/reports", tags=["admin-reports"])


@router.get("/summary", response_model=AdminReportSummary)
def get_admin_summary(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
    all_time: Annotated[bool, Query()] = False,
) -> AdminReportSummary:
    """Return aggregate operational KPIs for the admin dashboard."""
    return reports_service.get_summary(
        db,
        start_date=start_date,
        end_date=end_date,
        all_time=all_time,
    )


@router.get("/trends", response_model=AdminRevenueTrendsResponse)
def get_admin_trends(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    granularity: Annotated[Literal["daily", "weekly", "monthly"], Query()] = "daily",
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
    all_time: Annotated[bool, Query()] = False,
) -> AdminRevenueTrendsResponse:
    """Return IST-bucketed revenue and order-count time series."""
    return reports_service.get_trends(
        db,
        granularity=granularity,
        start_date=start_date,
        end_date=end_date,
        all_time=all_time,
    )


@router.get("/breakdowns", response_model=AdminAnalyticsBreakdownsResponse)
def get_admin_breakdowns(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
    all_time: Annotated[bool, Query()] = False,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> AdminAnalyticsBreakdownsResponse:
    """Return top-product, category, and order-status breakdowns."""
    return reports_service.get_breakdowns(
        db,
        start_date=start_date,
        end_date=end_date,
        all_time=all_time,
        limit=limit,
    )


@router.get("/orders.csv")
def export_orders_csv(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    start_date: Annotated[date | None, Query()] = None,
    end_date: Annotated[date | None, Query()] = None,
    all_time: Annotated[bool, Query()] = True,
) -> StreamingResponse:
    """Stream orders as a downloadable CSV report."""
    start_dt, end_dt_exclusive, _, _ = reports_service.resolve_ist_date_range(
        start_date=start_date,
        end_date=end_date,
        all_time=all_time,
    )
    orders = reports_repo.list_orders_for_csv(
        db,
        start_dt=start_dt,
        end_dt_exclusive=end_dt_exclusive,
    )
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["id", "order_number", "status", "payment_status", "total_minor", "currency", "created_at"]
    )
    for order in orders:
        writer.writerow(
            [
                str(order.id),
                order.order_number,
                order.status,
                order.payment_status,
                order.total_minor,
                order.currency,
                order.created_at.isoformat(),
            ]
        )
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="orders.csv"'},
    )
