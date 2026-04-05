"""
Run once to populate the database with sample users and financial records.

    python seed.py

Creates:
    admin@finance.dev   / admin123   (role: admin)
    analyst@finance.dev / analyst123 (role: analyst)
    viewer@finance.dev  / viewer123  (role: viewer)

Plus 40 randomised financial records spread across 6 months.
"""

import asyncio
import random
from datetime import date, timedelta

from sqlalchemy import select

from app.database import AsyncSessionLocal, Base, engine
from app.models.record import FinancialRecord, TransactionType
from app.models.user import Role, User
from app.services.auth_service import hash_password

SEED_USERS = [
    {"full_name": "Admin User", "email": "admin@finance.dev", "password": "admin123", "role": Role.admin},
    {"full_name": "Alice Analyst", "email": "analyst@finance.dev", "password": "analyst123", "role": Role.analyst},
    {"full_name": "Victor Viewer", "email": "viewer@finance.dev", "password": "viewer123", "role": Role.viewer},
]

CATEGORIES_INCOME = ["salary", "freelance", "investments", "rental"]
CATEGORIES_EXPENSE = ["rent", "groceries", "utilities", "transport", "entertainment", "healthcare", "subscriptions"]


def random_date(start: date, end: date) -> date:
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta))


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # Create users
        user_ids = {}
        for u in SEED_USERS:
            existing = await db.execute(select(User).where(User.email == u["email"]))
            if existing.scalar_one_or_none():
                print(f"  skipping {u['email']} (already exists)")
                continue
            user = User(
                full_name=u["full_name"],
                email=u["email"],
                hashed_password=hash_password(u["password"]),
                role=u["role"],
            )
            db.add(user)
            await db.flush()
            user_ids[u["email"]] = user.id
            print(f"  created {u['email']} ({u['role'].value})")

        await db.commit()

        # Reload IDs in case some users already existed
        for u in SEED_USERS:
            result = await db.execute(select(User).where(User.email == u["email"]))
            user_ids[u["email"]] = result.scalar_one().id

        admin_id = user_ids["admin@finance.dev"]
        analyst_id = user_ids["analyst@finance.dev"]

        # Create financial records
        start_date = date.today().replace(day=1) - timedelta(days=180)
        end_date = date.today()

        records = []
        for _ in range(25):  # 25 expenses
            records.append(FinancialRecord(
                amount=round(random.uniform(50, 5000), 2),
                type=TransactionType.expense,
                category=random.choice(CATEGORIES_EXPENSE),
                date=random_date(start_date, end_date),
                notes=f"Sample expense entry",
                created_by=random.choice([admin_id, analyst_id]),
            ))

        for _ in range(15):  # 15 income entries
            records.append(FinancialRecord(
                amount=round(random.uniform(1000, 20000), 2),
                type=TransactionType.income,
                category=random.choice(CATEGORIES_INCOME),
                date=random_date(start_date, end_date),
                notes=f"Sample income entry",
                created_by=random.choice([admin_id, analyst_id]),
            ))

        for r in records:
            db.add(r)

        await db.commit()
        print(f"\n  seeded {len(records)} financial records.")
        print("\nDone! Login credentials:")
        for u in SEED_USERS:
            print(f"  {u['role'].value:10s}  {u['email']}  /  {u['password']}")


if __name__ == "__main__":
    asyncio.run(seed())
