from collections import defaultdict
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.record import FinancialRecord, TransactionType
from app.schemas.record import RecordFilter
from app.services.record_service import _apply_filters, _base_query


async def get_summary(filters: RecordFilter, db: AsyncSession) -> dict:
    """
    Core dashboard summary: total income, total expenses, net balance,
    and a per-category breakdown with percentage-of-total share.
    Filters (date range, type, category) apply consistently so the
    dashboard can be scoped to e.g. a specific month or category.
    """
    query = _apply_filters(_base_query(), filters)
    result = await db.execute(query)
    records = result.scalars().all()

    total_income = sum(r.amount for r in records if r.type == TransactionType.income)
    total_expenses = sum(r.amount for r in records if r.type == TransactionType.expense)
    net_balance = total_income - total_expenses

    category_totals: dict[str, dict] = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    for r in records:
        category_totals[r.category][r.type.value] += r.amount

    total_flow = total_income + total_expenses or 1  # avoid ZeroDivisionError
    category_breakdown = [
        {
            "category": cat,
            "income": round(vals["income"], 2),
            "expense": round(vals["expense"], 2),
            "net": round(vals["income"] - vals["expense"], 2),
            "share_pct": round((vals["income"] + vals["expense"]) / total_flow * 100, 1),
        }
        for cat, vals in sorted(category_totals.items())
    ]

    return {
        "total_income": round(total_income, 2),
        "total_expenses": round(total_expenses, 2),
        "net_balance": round(net_balance, 2),
        "record_count": len(records),
        "category_breakdown": category_breakdown,
    }


async def get_monthly_trends(year: int, db: AsyncSession) -> list[dict]:
    """
    Returns income, expenses, net, and month-over-month net change
    for every month in the given year. The MoM delta is what separates
    this from a simple GROUP BY — it tells you whether things are improving.
    """
    result = await db.execute(
        _base_query().where(
            func.strftime("%Y", FinancialRecord.date) == str(year)
        )
    )
    records = result.scalars().all()

    monthly: dict[int, dict] = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    for r in records:
        month = r.date.month
        monthly[month][r.type.value] += r.amount

    trends = []
    prev_net = None
    for month in range(1, 13):
        income = round(monthly[month]["income"], 2)
        expense = round(monthly[month]["expense"], 2)
        net = round(income - expense, 2)
        mom_change = round(net - prev_net, 2) if prev_net is not None else None
        trends.append({
            "month": month,
            "month_name": date(year, month, 1).strftime("%B"),
            "income": income,
            "expense": expense,
            "net": net,
            "mom_net_change": mom_change,
        })
        prev_net = net

    return trends


async def get_recent_activity(limit: int, db: AsyncSession) -> list[FinancialRecord]:
    result = await db.execute(
        _base_query()
        .order_by(FinancialRecord.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())
