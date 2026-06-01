from __future__ import annotations

import pytest
from httpx import AsyncClient

from tests.helpers import VALID_PASSWORD, login, refresh_cookie, register

pytestmark = pytest.mark.anyio


async def test_register_creates_user_token_and_refresh_cookie(client: AsyncClient) -> None:
    response = await register(client, email="  USER@example.COM  ")

    assert response.status_code == 201
    assert response.json()["data"]["user"] == {"id": 1, "email": "user@example.com"}
    assert isinstance(response.json()["data"]["token"], str)
    assert "passwordHash" not in response.json()["data"]["user"]
    assert refresh_cookie(response).startswith("refreshToken=")


async def test_register_validation(client: AsyncClient) -> None:
    response = await client.post(
        "/v1/auth/register",
        json={"email": "not-an-email", "password": VALID_PASSWORD},
    )

    assert response.status_code == 400
    assert response.json()["message"] == "Invalid request"
    assert response.json()["details"]["email"] == ["A valid email is required"]


async def test_login_rejects_wrong_password_generically(client: AsyncClient) -> None:
    await register(client)

    response = await login(client, password="wrong-password")

    assert response.status_code == 401
    assert response.json()["message"] == "Invalid email or password"


async def test_me_requires_and_accepts_access_token(client: AsyncClient) -> None:
    missing = await client.get("/v1/auth/me")
    assert missing.status_code == 401
    assert missing.json()["message"] == "Authentication required"

    register_response = await register(client)
    token = register_response.json()["data"]["token"]

    response = await client.get("/v1/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["data"]["user"] == {"id": 1, "email": "user@example.com"}


async def test_refresh_rotates_cookie(client: AsyncClient) -> None:
    register_response = await register(client)
    first_cookie = refresh_cookie(register_response)

    response = await client.post("/v1/auth/refresh", headers={"Cookie": first_cookie})

    assert response.status_code == 200
    assert isinstance(response.json()["data"]["token"], str)
    assert refresh_cookie(response) != first_cookie


async def test_logout_revokes_refresh_cookie(client: AsyncClient) -> None:
    register_response = await register(client)
    cookie = refresh_cookie(register_response)

    response = await client.post("/v1/auth/logout", headers={"Cookie": cookie})

    assert response.status_code == 204
    assert response.headers.get("set-cookie", "").startswith("refreshToken=")
