"""Admin analytics, summary, trend, breakdown, and CSV export repository."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.product_variant import ProductVariant
from app.models.user import User
from app.schemas.admin import (
    AdminCategoryBreakdownItem,
    AdminOrderStatusBreakdownItem,
    AdminReportSummary,
    AdminRevenueTrendPoint,
    AdminTopProductMetric,
)
from app.schemas.common import Money

_PENDING_STATUSES = (
    "pending_payment",
    "confirmed",
    "processing",
    "packed",
    "out_for_delivery",
)
_EXCLUDED_REVENUE_STATUSES = ("cancelled", "failed")
_GRANULARITY_TO_TRUNC = {
    "daily": "day",
    "weekly": "week",
    "monthly": "month",
}


def _order_date_filters(
    *,
    start_dt: datetime | None,
    end_dt_exclusive: datetime | None,
) -> list[object]:
    filters: list[object] = []
    if start_dt is not None:
        filters.append(Order.created_at >= start_dt)
    if end_dt_exclusive is not None:
        filters.append(Order.created_at < end_dt_exclusive)
    return filters


def get_summary_metrics(
    session: Session,
    *,
    start_dt: datetime | None = None,
    end_dt_exclusive: datetime | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    all_time: bool = True,
) -> AdminReportSummary:
    """Compute aggregate dashboard KPIs with gross, collected, and net revenue."""
    date_filters = _order_date_filters(start_dt=start_dt, end_dt_exclusive=end_dt_exclusive)

    total_orders = session.execute(
        select(func.count(Order.id)).where(*date_filters)
    ).scalar_one()

    gross_revenue_minor = session.execute(
        select(func.coalesce(func.sum(Order.total_minor), 0)).where(
            Order.status.notin_(_EXCLUDED_REVENUE_STATUSES),
            *date_filters,
        )
    ).scalar_one()

    collected_revenue_minor = session.execute(
        select(func.coalesce(func.sum(Order.total_minor), 0)).where(
            Order.status.notin_(_EXCLUDED_REVENUE_STATUSES),
            Order.payment_status == "captured",
            *date_filters,
        )
    ).scalar_one()

    pending_orders = session.execute(
        select(func.count(Order.id)).where(
            Order.status.in_(_PENDING_STATUSES),
            *date_filters,
        )
    ).scalar_one()

    active_products = session.execute(
        select(func.count(Product.id)).where(Product.status == "active")
    ).scalar_one()

    total_customers = session.execute(
        select(func.count(User.id)).where(User.role == "customer")
    ).scalar_one()

    collected_money = Money(amount_minor=int(collected_revenue_minor or 0), currency="INR")
    gross_money = Money(amount_minor=int(gross_revenue_minor or 0), currency="INR")
    # Refunds table is not yet implemented; net_revenue equals collected_revenue.
    net_money = Money(amount_minor=collected_money.amount_minor, currency="INR")

    return AdminReportSummary(
        total_orders=int(total_orders or 0),
        total_revenue=collected_money,
        gross_revenue=gross_money,
        collected_revenue=collected_money,
        net_revenue=net_money,
        refunds_represented=False,
        pending_orders=int(pending_orders or 0),
        active_products=int(active_products or 0),
        total_customers=int(total_customers or 0),
        timezone="Asia/Kolkata",
        start_date=start_date,
        end_date=end_date,
        all_time=all_time,
    )


def get_revenue_trends(
    session: Session,
    *,
    granularity: Literal["daily", "weekly", "monthly"],
    start_dt: datetime | None,
    end_dt_exclusive: datetime | None,
) -> list[AdminRevenueTrendPoint]:
    """Aggregate order count and revenue into Asia/Kolkata calendar buckets."""
    trunc_unit = _GRANULARITY_TO_TRUNC[granularity]
    ist_ts = func.timezone("Asia/Kolkata", Order.created_at)
    bucket_expr = func.date_trunc(trunc_unit, ist_ts)
    date_filters = _order_date_filters(start_dt=start_dt, end_dt_exclusive=end_dt_exclusive)

    gross_case = case(
        (Order.status.notin_(_EXCLUDED_REVENUE_STATUSES), Order.total_minor),
        else_=0,
    )
    collected_case = case(
        (
            (Order.status.notin_(_EXCLUDED_REVENUE_STATUSES))
            & (Order.payment_status == "captured"),
            Order.total_minor,
        ),
        else_=0,
    )

    stmt = (
        select(
            bucket_expr.label("bucket"),
            func.count(Order.id).label("order_count"),
            func.coalesce(func.sum(gross_case), 0).label("gross_minor"),
            func.coalesce(func.sum(collected_case), 0).label("collected_minor"),
        )
        .where(*date_filters)
        .group_by(bucket_expr)
        .order_by(bucket_expr.asc())
    )
    rows = session.execute(stmt).all()

    points: list[AdminRevenueTrendPoint] = []
    for row in rows:
        bucket_dt = row.bucket
        bucket_d = bucket_dt.date() if isinstance(bucket_dt, datetime) else bucket_dt
        label = bucket_d.strftime("%Y-%m") if granularity == "monthly" else bucket_d.isoformat()
        collected = Money(amount_minor=int(row.collected_minor or 0), currency="INR")
        points.append(
            AdminRevenueTrendPoint(
                bucket_start=bucket_d,
                label=label,
                order_count=int(row.order_count or 0),
                gross_revenue=Money(amount_minor=int(row.gross_minor or 0), currency="INR"),
                collected_revenue=collected,
                net_revenue=Money(amount_minor=collected.amount_minor, currency="INR"),
            )
        )
    return points


def get_top_products(
    session: Session,
    *,
    start_dt: datetime | None,
    end_dt_exclusive: datetime | None,
    limit: int,
) -> list[AdminTopProductMetric]:
    """Aggregate top products by collected and gross revenue from persisted order_items."""
    date_filters = _order_date_filters(start_dt=start_dt, end_dt_exclusive=end_dt_exclusive)
    collected_case = case(
        (Order.payment_status == "captured", OrderItem.line_total_minor),
        else_=0,
    )
    gross_sum = func.coalesce(func.sum(OrderItem.line_total_minor), 0).label("gross_minor")
    collected_sum = func.coalesce(func.sum(collected_case), 0).label("collected_minor")
    units_sum = func.coalesce(func.sum(OrderItem.quantity), 0).label("units_sold")

    stmt = (
        select(
            Product.id,
            Product.name,
            units_sum,
            gross_sum,
            collected_sum,
        )
        .join(ProductVariant, ProductVariant.product_id == Product.id)
        .join(OrderItem, OrderItem.variant_id == ProductVariant.id)
        .join(Order, OrderItem.order_id == Order.id)
        .where(Order.status.notin_(_EXCLUDED_REVENUE_STATUSES), *date_filters)
        .group_by(Product.id, Product.name)
        .order_by(
            collected_sum.desc(),
            gross_sum.desc(),
            units_sum.desc(),
            Product.name.asc(),
        )
        .limit(limit)
    )
    return [
        AdminTopProductMetric(
            product_id=str(row.id),
            product_name=row.name,
            units_sold=int(row.units_sold or 0),
            gross_revenue=Money(amount_minor=int(row.gross_minor or 0), currency="INR"),
            collected_revenue=Money(amount_minor=int(row.collected_minor or 0), currency="INR"),
        )
        for row in session.execute(stmt).all()
    ]


def get_category_breakdown(
    session: Session,
    *,
    start_dt: datetime | None,
    end_dt_exclusive: datetime | None,
) -> list[AdminCategoryBreakdownItem]:
    """Aggregate sales and units by category from persisted order_items."""
    date_filters = _order_date_filters(start_dt=start_dt, end_dt_exclusive=end_dt_exclusive)
    collected_case = case(
        (Order.payment_status == "captured", OrderItem.line_total_minor),
        else_=0,
    )
    gross_sum = func.coalesce(func.sum(OrderItem.line_total_minor), 0).label("gross_minor")
    collected_sum = func.coalesce(func.sum(collected_case), 0).label("collected_minor")
    units_sum = func.coalesce(func.sum(OrderItem.quantity), 0).label("units_sold")

    stmt = (
        select(
            Category.id,
            Category.name,
            units_sum,
            gross_sum,
            collected_sum,
        )
        .join(Product, Product.category_id == Category.id)
        .join(ProductVariant, ProductVariant.product_id == Product.id)
        .join(OrderItem, OrderItem.variant_id == ProductVariant.id)
        .join(Order, OrderItem.order_id == Order.id)
        .where(Order.status.notin_(_EXCLUDED_REVENUE_STATUSES), *date_filters)
        .group_by(Category.id, Category.name)
        .order_by(collected_sum.desc(), gross_sum.desc(), Category.name.asc())
    )
    return [
        AdminCategoryBreakdownItem(
            category_id=str(row.id),
            category_name=row.name,
            units_sold=int(row.units_sold or 0),
            gross_revenue=Money(amount_minor=int(row.gross_minor or 0), currency="INR"),
            collected_revenue=Money(amount_minor=int(row.collected_minor or 0), currency="INR"),
        )
        for row in session.execute(stmt).all()
    ]


def get_order_status_breakdown(
    session: Session,
    *,
    start_dt: datetime | None,
    end_dt_exclusive: datetime | None,
) -> list[AdminOrderStatusBreakdownItem]:
    """Aggregate order counts and totals by order status."""
    date_filters = _order_date_filters(start_dt=start_dt, end_dt_exclusive=end_dt_exclusive)
    stmt = (
        select(
            Order.status,
            func.count(Order.id).label("order_count"),
            func.coalesce(func.sum(Order.total_minor), 0).label("gross_minor"),
        )
        .where(*date_filters)
        .group_by(Order.status)
        .order_by(Order.status.asc())
    )
    return [
        AdminOrderStatusBreakdownItem(
            status=row.status,
            order_count=int(row.order_count or 0),
            gross_revenue=Money(amount_minor=int(row.gross_minor or 0), currency="INR"),
        )
        for row in session.execute(stmt).all()
    ]


def count_orders_for_csv(
    session: Session,
    *,
    start_dt: datetime | None = None,
    end_dt_exclusive: datetime | None = None,
) -> int:
    """Count orders matching the CSV export date range."""
    date_filters = _order_date_filters(start_dt=start_dt, end_dt_exclusive=end_dt_exclusive)
    count = session.execute(select(func.count(Order.id)).where(*date_filters)).scalar_one()
    return int(count or 0)


def iter_orders_for_csv(
    session: Session,
    *,
    start_dt: datetime | None = None,
    end_dt_exclusive: datetime | None = None,
    max_rows: int = 5000,
    batch_size: int = 500,
):
    """Yield bounded orders newest-first in batches without unbounded memory materialization."""
    date_filters = _order_date_filters(start_dt=start_dt, end_dt_exclusive=end_dt_exclusive)
    stmt = (
        select(Order)
        .where(*date_filters)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .limit(max_rows)
        .execution_options(yield_per=batch_size)
    )
    yield from session.scalars(stmt)


def list_orders_for_csv(
    session: Session,
    *,
    start_dt: datetime | None = None,
    end_dt_exclusive: datetime | None = None,
    max_rows: int = 5000,
) -> list[Order]:
    """Return bounded orders ordered newest-first for CSV export."""
    date_filters = _order_date_filters(start_dt=start_dt, end_dt_exclusive=end_dt_exclusive)
    stmt = (
        select(Order)
        .where(*date_filters)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .limit(max_rows)
    )
    return list(session.scalars(stmt).all())
