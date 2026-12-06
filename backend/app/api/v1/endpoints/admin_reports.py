"""Admin analytics summary and CSV export endpoints."""

import csv
import io
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.models.user import User
from app.repositories import reports as reports_repo
from app.schemas.admin import AdminReportSummary

router = APIRouter(prefix="/admin/reports", tags=["admin-reports"])


@router.get("/summary", response_model=AdminReportSummary)
async def get_admin_summary(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AdminReportSummary:
    """Return aggregate operational KPIs for the admin dashboard."""
    return await reports_repo.get_summary_metrics(db)


@router.get("/orders.csv")
async def export_orders_csv(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> StreamingResponse:
    """Stream all orders as a downloadable CSV report."""
    orders = await reports_repo.list_orders_for_csv(db)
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
