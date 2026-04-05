import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base, get_db
from app.main import app

# Use a separate in-memory SQLite for tests so they never touch the real DB.
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSessionLocal = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


# ── Helper fixtures ───────────────────────────────────────────────────────────

async def _register_and_login(client: AsyncClient, email: str, password: str, role_override=None):
    await client.post("/auth/register", json={
        "full_name": "Test User",
        "email": email,
        "password": password,
    })

    if role_override:
        # Directly set role in DB for tests that need non-default roles.
        from sqlalchemy import select, update
        from app.models.user import User
        async with TestSessionLocal() as db:
            result = await db.execute(select(User).where(User.email == email))
            user = result.scalar_one()
            user.role = role_override
            await db.commit()

    res = await client.post("/auth/login", json={"email": email, "password": password})
    return res.json()["data"]["access_token"]


@pytest_asyncio.fixture
async def admin_token(client):
    from app.models.user import Role
    return await _register_and_login(client, "admin@test.com", "adminpass", Role.admin)


@pytest_asyncio.fixture
async def analyst_token(client):
    from app.models.user import Role
    return await _register_and_login(client, "analyst@test.com", "analystpass", Role.analyst)


@pytest_asyncio.fixture
async def viewer_token(client):
    return await _register_and_login(client, "viewer@test.com", "viewerpass")
