from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.database import Base, engine
from app.routers import auth, dashboard, records, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create all tables on startup. In production you'd use Alembic migrations instead."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="Finance Dashboard API",
    description=(
        "Backend for a multi-role finance dashboard. "
        "Supports JWT auth, role-based access control, financial record management, "
        "and dashboard-level analytics."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Centralised exception handlers ───────────────────────────────────────────
# Every error response follows the same envelope as success responses so the
# frontend never needs to special-case the shape of an error body.

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "message": exc.detail, "data": None},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Pull out the first validation error and surface it clearly.
    errors = exc.errors()
    first = errors[0]
    field = " → ".join(str(loc) for loc in first["loc"] if loc != "body")
    message = f"Validation error on '{field}': {first['msg']}" if field else first["msg"]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"success": False, "message": message, "data": errors},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"success": False, "message": "An unexpected error occurred.", "data": None},
    )


# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(records.router)
app.include_router(dashboard.router)


@app.get("/", tags=["Health"])
async def root():
    return {"success": True, "message": "Finance Dashboard API is running.", "data": None}


@app.get("/health", tags=["Health"])
async def health():
    return {"success": True, "message": "OK", "data": None}
