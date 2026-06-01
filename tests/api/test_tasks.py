from __future__ import annotations

import pytest
from httpx import AsyncClient

from tests.helpers import register_and_get_token

pytestmark = pytest.mark.anyio


async def auth_headers(client: AsyncClient, email: str = "user@example.com") -> dict[str, str]:
    token = await register_and_get_token(client, email=email)
    return {"Authorization": f"Bearer {token}"}


async def test_tasks_require_auth(client: AsyncClient) -> None:
    response = await client.get("/v1/tasks")

    assert response.status_code == 401
    assert response.json()["message"] == "Authentication required"


async def test_create_and_list_user_scoped_tasks(client: AsyncClient) -> None:
    first_headers = await auth_headers(client, "first@example.com")
    second_headers = await auth_headers(client, "second@example.com")

    await client.post("/v1/tasks", json={"title": "First task"}, headers=first_headers)
    await client.post("/v1/tasks", json={"title": "Second task"}, headers=second_headers)

    first_response = await client.get("/v1/tasks", headers=first_headers)
    second_response = await client.get("/v1/tasks", headers=second_headers)

    assert first_response.status_code == 200
    assert [task["title"] for task in first_response.json()["data"]] == ["First task"]
    assert [task["title"] for task in second_response.json()["data"]] == ["Second task"]


async def test_create_task_normalizes_input(client: AsyncClient) -> None:
    headers = await auth_headers(client)

    response = await client.post(
        "/v1/tasks",
        json={"title": "  Ship tests  ", "description": ""},
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["data"]["title"] == "Ship tests"
    assert response.json()["data"]["description"] is None
    assert response.json()["data"]["completed"] is False
    assert response.json()["data"]["userId"] == 1


async def test_task_validation(client: AsyncClient) -> None:
    headers = await auth_headers(client)

    response = await client.post("/v1/tasks", json={"title": "   "}, headers=headers)

    assert response.status_code == 400
    assert response.json()["details"]["title"] == ["Title is required"]


async def test_toggle_and_delete_own_task_only(client: AsyncClient) -> None:
    first_headers = await auth_headers(client, "first@example.com")
    second_headers = await auth_headers(client, "second@example.com")

    first_task = await client.post("/v1/tasks", json={"title": "Mine"}, headers=first_headers)
    second_task = await client.post("/v1/tasks", json={"title": "Theirs"}, headers=second_headers)

    forbidden_toggle = await client.patch(
        f"/v1/tasks/{second_task.json()['data']['id']}",
        headers=first_headers,
    )
    assert forbidden_toggle.status_code == 404

    toggle = await client.patch(
        f"/v1/tasks/{first_task.json()['data']['id']}",
        headers=first_headers,
    )
    assert toggle.status_code == 200
    assert toggle.json()["data"]["completed"] is True

    delete = await client.delete(
        f"/v1/tasks/{first_task.json()['data']['id']}",
        headers=first_headers,
    )
    assert delete.status_code == 204
