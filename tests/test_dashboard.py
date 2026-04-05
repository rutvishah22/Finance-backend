import pytest


@pytest.mark.asyncio
async def test_summary_empty_db(client, analyst_token):
    res = await client.get("/dashboard/summary", headers={"Authorization": f"Bearer {analyst_token}"})
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["total_income"] == 0.0
    assert data["total_expenses"] == 0.0
    assert data["net_balance"] == 0.0


@pytest.mark.asyncio
async def test_summary_with_records(client, admin_token):
    await client.post("/records/", json={"amount": 5000, "type": "income", "category": "salary", "date": "2024-01-15"}, headers={"Authorization": f"Bearer {admin_token}"})
    await client.post("/records/", json={"amount": 1200, "type": "expense", "category": "rent", "date": "2024-01-20"}, headers={"Authorization": f"Bearer {admin_token}"})

    res = await client.get("/dashboard/summary", headers={"Authorization": f"Bearer {admin_token}"})
    data = res.json()["data"]
    assert data["total_income"] == 5000.0
    assert data["total_expenses"] == 1200.0
    assert data["net_balance"] == 3800.0
    assert len(data["category_breakdown"]) == 2


@pytest.mark.asyncio
async def test_monthly_trends(client, admin_token):
    await client.post("/records/", json={"amount": 3000, "type": "income", "category": "freelance", "date": "2024-06-10"}, headers={"Authorization": f"Bearer {admin_token}"})

    res = await client.get("/dashboard/trends/2024", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    months = res.json()["data"]
    assert len(months) == 12
    june = months[5]  # index 5 = month 6
    assert june["income"] == 3000.0
    assert june["month_name"] == "June"


@pytest.mark.asyncio
async def test_recent_activity(client, admin_token):
    for i in range(5):
        await client.post("/records/", json={"amount": float(i + 1) * 100, "type": "expense", "category": "groceries", "date": f"2024-0{i+1}-01"}, headers={"Authorization": f"Bearer {admin_token}"})

    res = await client.get("/dashboard/recent?limit=3", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert len(res.json()["data"]) == 3
