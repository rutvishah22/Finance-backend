from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_role
from app.models.user import Role, User
from app.schemas.common import ok
from app.schemas.user import UserOut, UserRoleUpdate, UserStatusUpdate
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", summary="Get your own profile")
async def get_me(current_user: User = Depends(get_current_user)):
    """Any authenticated user can view their own profile."""
    return ok(UserOut.model_validate(current_user))


@router.get(
    "/",
    summary="List all users (admin only)",
    dependencies=[Depends(require_role(Role.admin))],
)
async def list_users(db: AsyncSession = Depends(get_db)):
    users = await user_service.list_users(db)
    return ok([UserOut.model_validate(u) for u in users])


@router.get(
    "/{user_id}",
    summary="Get a specific user (admin only)",
    dependencies=[Depends(require_role(Role.admin))],
)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
    user = await user_service.get_user_by_id(user_id, db)
    return ok(UserOut.model_validate(user))


@router.patch(
    "/{user_id}/role",
    summary="Change a user's role (admin only)",
    dependencies=[Depends(require_role(Role.admin))],
)
async def update_role(user_id: int, data: UserRoleUpdate, db: AsyncSession = Depends(get_db)):
    user = await user_service.update_user_role(user_id, data, db)
    return ok(UserOut.model_validate(user), message="Role updated successfully.")


@router.patch(
    "/{user_id}/status",
    summary="Activate or deactivate a user (admin only)",
    dependencies=[Depends(require_role(Role.admin))],
)
async def update_status(user_id: int, data: UserStatusUpdate, db: AsyncSession = Depends(get_db)):
    user = await user_service.update_user_status(user_id, data, db)
    status_str = "activated" if data.is_active else "deactivated"
    return ok(UserOut.model_validate(user), message=f"User {status_str} successfully.")


@router.delete(
    "/{user_id}",
    summary="Delete a user (admin only)",
    dependencies=[Depends(require_role(Role.admin))],
)
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await user_service.delete_user(user_id, current_user.id, db)
    return ok(message="User deleted successfully.")
