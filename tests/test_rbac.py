"""
These tests specifically verify RBAC enforcement — the most important
correctness property of this system. If role boundaries are wrong,
the entire access model is broken regardless of how clean the rest is.
"""

import pytest

RECORD_PAYLOAD = {
    "amount": 1500.0,
    "type": "income",
    "category": "salary",
    "date": "2024-03-01",
    "notes": "March salary",
}


# ── Record creation ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_viewer_cannot_create_record(client, viewer_token):
    res = await client.post(
        "/records/",
        json=RECORD_PAYLOAD,
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert res.status_code == 403
    assert res.json()["success"] is False


@pytest.mark.asyncio
async def test_analyst_can_create_record(client, analyst_token):
    res = await client.post(
        "/records/",
        json=RECORD_PAYLOAD,
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert res.status_code == 200
    assert res.json()["data"]["amount"] == 1500.0


@pytest.mark.asyncio
async def test_admin_can_create_record(client, admin_token):
    res = await client.post(
        "/records/",
        json=RECORD_PAYLOAD,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200


# ── Record deletion ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_analyst_cannot_delete_record(client, analyst_token, admin_token):
    create_res = await client.post(
        "/records/",
        json=RECORD_PAYLOAD,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    record_id = create_res.json()["data"]["id"]

    res = await client.delete(
        f"/records/{record_id}",
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_delete_record(client, admin_token):
    create_res = await client.post(
        "/records/",
        json=RECORD_PAYLOAD,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    record_id = create_res.json()["data"]["id"]

    res = await client.delete(
        f"/records/{record_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200

    # Soft delete — record should no longer appear in listing
    list_res = await client.get(
        "/records/",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    ids = [r["id"] for r in list_res.json()["data"]["items"]]
    assert record_id not in ids


# ── User management ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_viewer_cannot_list_users(client, viewer_token):
    res = await client.get("/users/", headers={"Authorization": f"Bearer {viewer_token}"})
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_list_users(client, admin_token):
    res = await client.get("/users/", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert isinstance(res.json()["data"], list)


# ── Dashboard access ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_viewer_can_access_summary(client, viewer_token):
    res = await client.get("/dashboard/summary", headers={"Authorization": f"Bearer {viewer_token}"})
    assert res.status_code == 200


@pytest.mark.asyncio
async def test_viewer_cannot_access_trends(client, viewer_token):
    res = await client.get("/dashboard/trends/2024", headers={"Authorization": f"Bearer {viewer_token}"})
    assert res.status_code == 403


# ── Unauthenticated access ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_no_token_returns_401(client):
    res = await client.get("/records/")
    assert res.status_code == 403  # HTTPBearer returns 403 when header is missing
