from __future__ import annotations

from fastapi import APIRouter

from app.features.auth.router import router as auth_router
from app.features.people.router import router as people_router
from app.features.tasks.router import router as tasks_router

router = APIRouter(prefix="/v1")


@router.get("")
async def root() -> dict[str, str]:
    return {"message": "Root API response"}


router.include_router(auth_router)
router.include_router(people_router)
router.include_router(tasks_router)
