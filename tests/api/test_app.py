from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.anyio


async def test_root_response_and_request_id(client: AsyncClient) -> None:
    response = await client.get("/", headers={"X-Request-ID": "client-request-id"})

    assert response.status_code == 200
    assert response.json() == {"message": "Response from server"}
    assert response.headers["x-request-id"] == "client-request-id"


async def test_not_found_response_includes_request_id(client: AsyncClient) -> None:
    response = await client.get("/what-is-this-even")

    assert response.status_code == 404
    assert response.json()["message"] == "Not Found - /what-is-this-even"
    assert response.headers["x-request-id"] == response.json()["requestId"]


async def test_v1_root(client: AsyncClient) -> None:
    response = await client.get("/v1")

    assert response.status_code == 200
    assert response.json() == {"message": "Root API response"}
