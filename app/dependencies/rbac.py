from typing import Callable

from fastapi import Depends, HTTPException, status

from app.dependencies.auth import get_current_user
from app.models.user import Role, User


def require_role(*allowed_roles: Role) -> Callable:
    """
    Dependency factory for role-based access control.

    Usage:
        @router.post("/records", dependencies=[Depends(require_role(Role.admin, Role.analyst))])

    Any role not in `allowed_roles` receives a 403 immediately — the service
    layer never even runs. This keeps authorization at the boundary.
    """

    async def check_role(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Access denied. Required role(s): "
                    f"{', '.join(r.value for r in allowed_roles)}. "
                    f"Your role: {current_user.role.value}."
                ),
            )
        return current_user

    return check_role
