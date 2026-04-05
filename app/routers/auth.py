from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.common import ok
from app.schemas.user import TokenOut, UserLogin, UserOut, UserRegister
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", summary="Register a new user account")
async def register(data: UserRegister, db: AsyncSession = Depends(get_db)):
    user = await auth_service.register_user(data, db)
    return ok(UserOut.model_validate(user), message="Account created successfully.")


@router.post("/login", summary="Login and receive a JWT token")
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    user = await auth_service.authenticate_user(data.email, data.password, db)
    token = auth_service.create_access_token(user)
    return ok(
        TokenOut(access_token=token, user=UserOut.model_validate(user)),
        message="Login successful.",
    )
