from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_role
from app.models.record import TransactionType
from app.models.user import Role, User
from app.schemas.common import ok
from app.schemas.record import RecordCreate, RecordFilter, RecordOut, RecordUpdate
from app.services import record_service

router = APIRouter(prefix="/records", tags=["Financial Records"])

_read_roles = (Role.viewer, Role.analyst, Role.admin)
_write_roles = (Role.analyst, Role.admin)
_delete_roles = (Role.admin,)


@router.get("/", summary="List financial records with filters and pagination")
async def list_records(
    type: Optional[TransactionType] = Query(None),
    category: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(*_read_roles)),
):
    filters = RecordFilter(
        type=type,
        category=category,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )
    result = await record_service.list_records(filters, db)
    result["items"] = [RecordOut.model_validate(r) for r in result["items"]]
    return ok(result)


@router.get("/{record_id}", summary="Get a single record by ID")
async def get_record(
    record_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(*_read_roles)),
):
    record = await record_service.get_record(record_id, db)
    return ok(RecordOut.model_validate(record))


@router.post("/", summary="Create a new financial record (analyst, admin)")
async def create_record(
    data: RecordCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(*_write_roles)),
):
    record = await record_service.create_record(data, current_user, db)
    return ok(RecordOut.model_validate(record), message="Record created successfully.")


@router.patch("/{record_id}", summary="Update a financial record (analyst, admin)")
async def update_record(
    record_id: int,
    data: RecordUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(*_write_roles)),
):
    record = await record_service.update_record(record_id, data, current_user, db)
    return ok(RecordOut.model_validate(record), message="Record updated successfully.")


@router.delete("/{record_id}", summary="Soft-delete a record (admin only)")
async def delete_record(
    record_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(*_delete_roles)),
):
    await record_service.delete_record(record_id, current_user, db)
    return ok(message="Record deleted successfully.")
