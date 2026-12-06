"""Admin summary and CSV export repository."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order
from app.models.product import Product
from app.models.user import User
from app.schemas.admin import AdminReportSummary
from app.schemas.common import Money

_PENDING_STATUSES = (
    "pending_payment",
    "confirmed",
    "processing",
    "packed",
    "out_for_delivery",
)


async def get_summary_metrics(session: AsyncSession) -> AdminReportSummary:
    """Compute aggregate dashboard KPIs."""
    total_orders = (
        await session.execute(select(func.count(Order.id)))
    ).scalar_one()

    total_revenue_minor = (
        await session.execute(
            select(func.coalesce(func.sum(Order.total_minor), 0)).where(
                Order.status.notin_(("cancelled", "failed"))
            )
        )
    ).scalar_one()

    pending_orders = (
        await session.execute(
            select(func.count(Order.id)).where(Order.status.in_(_PENDING_STATUSES))
        )
    ).scalar_one()

    active_products = (
        await session.execute(
            select(func.count(Product.id)).where(Product.status == "active")
        )
    ).scalar_one()

    total_customers = (
        await session.execute(
            select(func.count(User.id)).where(User.role == "customer")
        )
    ).scalar_one()

    return AdminReportSummary(
        total_orders=int(total_orders or 0),
        total_revenue=Money(amount_minor=int(total_revenue_minor or 0), currency="INR"),
        pending_orders=int(pending_orders or 0),
        active_products=int(active_products or 0),
        total_customers=int(total_customers or 0),
    )


async def list_orders_for_csv(session: AsyncSession) -> list[Order]:
    """Return all orders ordered newest-first for CSV export."""
    stmt = select(Order).order_by(Order.created_at.desc(), Order.id.desc())
    return list((await session.execute(stmt)).scalars().all())
