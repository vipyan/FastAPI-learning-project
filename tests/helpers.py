from __future__ import annotations

from httpx import AsyncClient, Response

VALID_PASSWORD = "correct-password"


async def register(
    client: AsyncClient,
    email: str = "user@example.com",
    password: str = VALID_PASSWORD,
) -> Response:
    return await client.post("/v1/auth/register", json={"email": email, "password": password})


async def login(
    client: AsyncClient,
    email: str = "user@example.com",
    password: str = VALID_PASSWORD,
) -> Response:
    return await client.post("/v1/auth/login", json={"email": email, "password": password})


async def register_and_get_token(client: AsyncClient, email: str = "user@example.com") -> str:
    response = await register(client, email=email)
    assert response.status_code == 201
    return response.json()["data"]["token"]


def refresh_cookie(response: Response) -> str:
    cookie = response.headers.get("set-cookie")
    assert cookie is not None
    assert cookie.startswith("refreshToken=")
    return cookie.split(";", 1)[0]
