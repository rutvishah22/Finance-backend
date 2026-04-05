import pytest


RECORD = {
    "amount": 2500.0,
    "type": "expense",
    "category": "rent",
    "date": "2024-04-01",
    "notes": "Monthly rent",
}


@pytest.mark.asyncio
async def test_create_and_fetch_record(client, admin_token):
    res = await client.post("/records/", json=RECORD, headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    record = res.json()["data"]
    assert record["category"] == "rent"
    assert record["amount"] == 2500.0

    fetch = await client.get(f"/records/{record['id']}", headers={"Authorization": f"Bearer {admin_token}"})
    assert fetch.status_code == 200
    assert fetch.json()["data"]["id"] == record["id"]


@pytest.mark.asyncio
async def test_update_record(client, admin_token):
    res = await client.post("/records/", json=RECORD, headers={"Authorization": f"Bearer {admin_token}"})
    record_id = res.json()["data"]["id"]

    update = await client.patch(
        f"/records/{record_id}",
        json={"amount": 3000.0, "notes": "Rent increased"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert update.status_code == 200
    assert update.json()["data"]["amount"] == 3000.0
    assert update.json()["data"]["updated_by"] is not None


@pytest.mark.asyncio
async def test_filter_by_type(client, admin_token):
    await client.post("/records/", json={**RECORD, "type": "income", "category": "salary"}, headers={"Authorization": f"Bearer {admin_token}"})
    await client.post("/records/", json=RECORD, headers={"Authorization": f"Bearer {admin_token}"})

    res = await client.get("/records/?type=income", headers={"Authorization": f"Bearer {admin_token}"})
    items = res.json()["data"]["items"]
    assert all(r["type"] == "income" for r in items)


@pytest.mark.asyncio
async def test_pagination(client, admin_token):
    for i in range(5):
        await client.post("/records/", json={**RECORD, "amount": float(i + 1) * 100}, headers={"Authorization": f"Bearer {admin_token}"})

    res = await client.get("/records/?page=1&page_size=2", headers={"Authorization": f"Bearer {admin_token}"})
    data = res.json()["data"]
    assert len(data["items"]) == 2
    assert data["total"] == 5
    assert data["total_pages"] == 3


@pytest.mark.asyncio
async def test_negative_amount_rejected(client, admin_token):
    res = await client.post(
        "/records/",
        json={**RECORD, "amount": -100},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 422


@pytest.mark.asyncio
async def test_fetch_nonexistent_record(client, admin_token):
    res = await client.get("/records/99999", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 404
