from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.anyio


async def test_people_empty(client: AsyncClient) -> None:
    response = await client.get("/v1/people")

    assert response.status_code == 200
    assert response.json() == {"data": []}
