# Finance Dashboard Backend

A REST API backend for a finance dashboard system with role-based access control, built using FastAPI and SQLite.

---

## Tech Stack

- **FastAPI** — chosen because it's async-native and I've been working with it recently
- **SQLAlchemy (async) + aiosqlite** — async ORM with SQLite so there's no database setup needed
- **JWT (python-jose)** — stateless auth, role gets embedded in the token so I don't hit the DB on every request
- **Pydantic v2** — request validation and response serialization
- **pytest + pytest-asyncio** — for testing the async routes

---

## Getting Started
```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Seed the database (creates finance.db and adds sample data)
python seed.py

# Run the server
uvicorn app.main:app --reload
```

Swagger UI available at: `http://localhost:8000/docs`

---

## Seeded Users

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@finance.dev | admin123 |
| Analyst | analyst@finance.dev | analyst123 |
| Viewer | viewer@finance.dev | viewer123 |

---

## Project Structure
```
app/
├── main.py               # App setup, exception handlers, router registration
├── config.py             # Env variables via pydantic-settings
├── database.py           # Async engine + session dependency
├── models/               # SQLAlchemy ORM models
├── schemas/              # Pydantic request/response schemas
├── routers/              # Route handlers (thin, just call services)
├── services/             # All business logic lives here
└── dependencies/         # Auth (JWT decode) and RBAC (require_role factory)
```
---

## API Overview

### Auth

| Method | Endpoint | Access |
|--------|----------|--------|
| POST | `/auth/register` | Public |
| POST | `/auth/login` | Public |

### Users

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/users/me` | Any logged in user |
| GET | `/users/` | Admin only |
| PATCH | `/users/{id}/role` | Admin only |
| PATCH | `/users/{id}/status` | Admin only |
| DELETE | `/users/{id}` | Admin only |

### Financial Records

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/records/` | All roles |
| GET | `/records/{id}` | All roles |
| POST | `/records/` | Analyst, Admin |
| PATCH | `/records/{id}` | Analyst, Admin |
| DELETE | `/records/{id}` | Admin only |

Records support filtering by `type`, `category`, `date_from`, `date_to` and pagination via `page` and `page_size`.

### Dashboard

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/dashboard/summary` | All roles |
| GET | `/dashboard/trends/{year}` | Analyst, Admin |
| GET | `/dashboard/recent` | Analyst, Admin |

---

## Role Permissions

| Action | Viewer | Analyst | Admin |
|--------|--------|---------|-------|
| View records and summary | yes | yes | yes |
| Trends and recent activity | no | yes | yes |
| Create and update records | no | yes | yes |
| Delete records | no | no | yes |
| Manage users | no | no | yes |

---

## Design Decisions

**Keeping routers thin**

I did not want business logic mixed into the route handlers. Every router just calls a service function and returns. This made testing much easier since I can test the service logic independently of the HTTP layer.

**RBAC as a dependency factory**

I implemented access control as a `require_role(*roles)` function that returns a FastAPI dependency. So on any route I can just write `Depends(require_role(Role.admin))` and it is done. I preferred this over middleware because middleware applies globally and you have to opt out per route. This way each route explicitly states what it requires, which is easier to read and reason about.

**Soft delete for records**

Financial records felt like the kind of data you should not permanently erase. If someone deletes a transaction by mistake, a hard delete makes recovery impossible. Soft delete just sets `is_deleted=True` and a base query helper filters them out automatically everywhere, so the rest of the code does not have to think about it.

**Audit trail on records**

Every record stores `created_by`, `updated_by`, and `updated_at`. For a finance system this felt necessary since you want to know who changed what and when. It also meant I needed to explicitly tell SQLAlchemy which foreign key to use for the `User.records` relationship since there are two foreign keys pointing back to the users table.

**Shared filter builder**

Both the records listing and the dashboard summary accept the same filters (date range, type, category). I put the filter logic in one `_apply_filters()` function inside `record_service.py` and the analytics service reuses it directly. This avoids duplicating the same conditional logic in two places.

**Response envelope**

Every response, success or error, returns `{"success": bool, "message": "...", "data": ...}`. I did this because inconsistent response shapes are annoying to work with on the frontend side. With a fixed shape you always know where to look.

**SQLite for storage**

I went with SQLite because the `DATABASE_URL` in `.env` is the only thing that needs to change to switch to Postgres. SQLAlchemy handles the rest. For this use case it keeps setup simple without giving up anything structurally.

---

## Assumptions

- Amounts are always positive. The `type` field (income or expense) carries the direction
- Categories get lowercased and stripped on save so `"Groceries"` and `"groceries"` do not end up as separate categories
- New users default to the `viewer` role. Only an admin can elevate them
- Soft deleted records are excluded from all queries and analytics

---

## Running Tests
```bash
pytest tests/ -v
```

Tests run against an in-memory SQLite database so they don't affect real data. Coverage includes auth flows, all RBAC boundaries, record CRUD, filtering, pagination, and dashboard aggregations.
