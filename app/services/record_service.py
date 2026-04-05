from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.record import FinancialRecord
from app.models.user import User
from app.schemas.record import RecordCreate, RecordFilter, RecordUpdate


def _base_query():
    """All record queries exclude soft-deleted rows by default."""
    return select(FinancialRecord).where(FinancialRecord.is_deleted == False)


def _apply_filters(query, filters: RecordFilter):
    """
    Composable filter builder — stacks conditions only when provided.
    Keeping this separate from the route handler means it can be reused
    by the analytics service too, without duplicating filter logic.
    """
    if filters.type:
        query = query.where(FinancialRecord.type == filters.type)
    if filters.category:
        query = query.where(FinancialRecord.category == filters.category.strip().lower())
    if filters.date_from:
        query = query.where(FinancialRecord.date >= filters.date_from)
    if filters.date_to:
        query = query.where(FinancialRecord.date <= filters.date_to)
    return query


async def list_records(filters: RecordFilter, db: AsyncSession) -> dict:
    query = _apply_filters(_base_query(), filters)
    query = query.order_by(FinancialRecord.date.desc(), FinancialRecord.id.desc())

    # total count for pagination metadata
    count_result = await db.execute(query)
    total = len(count_result.scalars().all())

    # paginated slice
    offset = (filters.page - 1) * filters.page_size
    paginated = query.offset(offset).limit(filters.page_size)
    result = await db.execute(paginated)
    records = result.scalars().all()

    return {
        "items": records,
        "total": total,
        "page": filters.page,
        "page_size": filters.page_size,
        "total_pages": max(1, -(-total // filters.page_size)),  # ceiling division
    }


async def get_record(record_id: int, db: AsyncSession) -> FinancialRecord:
    result = await db.execute(
        _base_query().where(FinancialRecord.id == record_id)
    )
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found.")
    return record


async def create_record(data: RecordCreate, created_by: User, db: AsyncSession) -> FinancialRecord:
    record = FinancialRecord(
        **data.model_dump(),
        created_by=created_by.id,
    )
    db.add(record)
    await db.flush()
    return record


async def update_record(
    record_id: int, data: RecordUpdate, updated_by: User, db: AsyncSession
) -> FinancialRecord:
    record = await get_record(record_id, db)

    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(record, field, value)

    record.updated_by = updated_by.id
    record.updated_at = datetime.now(timezone.utc)
    await db.flush()
    return record


async def delete_record(record_id: int, deleted_by: User, db: AsyncSession) -> None:
    """Soft delete — sets is_deleted=True and stamps who deleted it and when."""
    record = await get_record(record_id, db)
    record.is_deleted = True
    record.updated_by = deleted_by.id
    record.updated_at = datetime.now(timezone.utc)
    await db.flush()
