from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import require_role
from app.models.record import TransactionType
from app.models.user import Role, User
from app.schemas.common import ok
from app.schemas.record import RecordFilter, RecordOut
from app.services import analytics_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

_summary_roles = (Role.viewer, Role.analyst, Role.admin)
_analytics_roles = (Role.analyst, Role.admin)


@router.get("/summary", summary="Overall financial summary (all roles)")
async def summary(
    type: Optional[TransactionType] = Query(None),
    category: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(*_summary_roles)),
):
    """
    Returns total income, expenses, net balance, and a category breakdown.
    All filters are optional — omit them to get the full picture.
    """
    filters = RecordFilter(type=type, category=category, date_from=date_from, date_to=date_to)
    data = await analytics_service.get_summary(filters, db)
    return ok(data)


@router.get("/trends/{year}", summary="Monthly income/expense trends for a year (analyst, admin)")
async def monthly_trends(
    year: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(*_analytics_roles)),
):
    """
    Returns 12 months of data including month-over-month net change.
    Useful for spotting spending trends over time.
    """
    data = await analytics_service.get_monthly_trends(year, db)
    return ok(data)


@router.get("/recent", summary="Recent financial activity (analyst, admin)")
async def recent_activity(
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(*_analytics_roles)),
):
    records = await analytics_service.get_recent_activity(limit, db)
    return ok([RecordOut.model_validate(r) for r in records])
