import pytest


@pytest.mark.asyncio
async def test_register_success(client):
    res = await client.post("/auth/register", json={
        "full_name": "Rutvi Shah",
        "email": "rutvi@test.com",
        "password": "securepass",
    })
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["email"] == "rutvi@test.com"
    assert body["data"]["role"] == "viewer"  # default role


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    payload = {"full_name": "Dup User", "email": "dup@test.com", "password": "pass123"}
    await client.post("/auth/register", json=payload)
    res = await client.post("/auth/register", json=payload)
    assert res.status_code == 409
    assert res.json()["success"] is False


@pytest.mark.asyncio
async def test_login_success(client):
    await client.post("/auth/register", json={
        "full_name": "Test", "email": "login@test.com", "password": "mypassword"
    })
    res = await client.post("/auth/login", json={"email": "login@test.com", "password": "mypassword"})
    assert res.status_code == 200
    data = res.json()["data"]
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    await client.post("/auth/register", json={
        "full_name": "Test", "email": "wrong@test.com", "password": "correct"
    })
    res = await client.post("/auth/login", json={"email": "wrong@test.com", "password": "wrong"})
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_register_short_password(client):
    res = await client.post("/auth/register", json={
        "full_name": "Test", "email": "short@test.com", "password": "ab"
    })
    assert res.status_code == 422
