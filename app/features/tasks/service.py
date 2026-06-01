from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.db.models.task import Task
from app.features.tasks.schemas import TaskCreate


async def list_tasks_for_user(db: AsyncSession, user_id: int) -> list[Task]:
    result = await db.execute(select(Task).where(Task.user_id == user_id).order_by(Task.id.asc()))
    return list(result.scalars())


async def create_task_for_user(db: AsyncSession, user_id: int, payload: TaskCreate) -> Task:
    task = Task(
        user_id=user_id,
        title=payload.title,
        description=payload.description,
        completed=False,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


async def find_task_for_user(db: AsyncSession, user_id: int, task_id: int) -> Task:
    task = await db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user_id))
    if not task:
        raise NotFoundError("Task not found")
    return task


async def toggle_task_for_user(db: AsyncSession, user_id: int, task_id: int) -> Task:
    task = await find_task_for_user(db, user_id, task_id)
    task.completed = not task.completed
    await db.commit()
    await db.refresh(task)
    return task


async def delete_task_for_user(db: AsyncSession, user_id: int, task_id: int) -> None:
    task = await find_task_for_user(db, user_id, task_id)
    await db.delete(task)
    await db.commit()
