from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import Role, User
from app.schemas.user import UserRoleUpdate, UserStatusUpdate


async def list_users(db: AsyncSession) -> list[User]:
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return list(result.scalars().all())


async def get_user_by_id(user_id: int, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return user


async def update_user_role(user_id: int, data: UserRoleUpdate, db: AsyncSession) -> User:
    user = await get_user_by_id(user_id, db)
    user.role = data.role
    await db.flush()
    return user


async def update_user_status(user_id: int, data: UserStatusUpdate, db: AsyncSession) -> User:
    user = await get_user_by_id(user_id, db)
    user.is_active = data.is_active
    await db.flush()
    return user


async def delete_user(user_id: int, requesting_user_id: int, db: AsyncSession) -> None:
    """Admins cannot delete themselves — that would be a fun way to lock out the system."""
    if user_id == requesting_user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own account.",
        )
    user = await get_user_by_id(user_id, db)
    await db.delete(user)
