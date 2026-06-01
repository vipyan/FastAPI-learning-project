from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path, status

from app.db.session import DbSession
from app.features.auth.dependencies import CurrentUser
from app.features.tasks import service
from app.features.tasks.schemas import TaskCreate, TaskOut
from app.schemas import DataEnvelope

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=DataEnvelope[list[TaskOut]])
async def list_tasks(current_user: CurrentUser, db: DbSession) -> dict[str, list[TaskOut]]:
    tasks = await service.list_tasks_for_user(db, current_user.id)
    return {"data": tasks}


@router.post("", status_code=status.HTTP_201_CREATED, response_model=DataEnvelope[TaskOut])
async def create_task(
    payload: TaskCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> dict[str, TaskOut]:
    task = await service.create_task_for_user(db, current_user.id, payload)
    return {"data": task}


@router.patch("/{id}", response_model=DataEnvelope[TaskOut])
async def toggle_task(
    id: Annotated[int, Path(gt=0)],
    current_user: CurrentUser,
    db: DbSession,
) -> dict[str, TaskOut]:
    task = await service.toggle_task_for_user(db, current_user.id, id)
    return {"data": task}


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    id: Annotated[int, Path(gt=0)],
    current_user: CurrentUser,
    db: DbSession,
) -> None:
    await service.delete_task_for_user(db, current_user.id, id)
