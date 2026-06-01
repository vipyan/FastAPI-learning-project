from __future__ import annotations

from fastapi import APIRouter

from app.db.session import DbSession
from app.features.people import service
from app.features.people.schemas import PersonOut
from app.schemas import DataEnvelope

router = APIRouter(prefix="/people", tags=["people"])


@router.get("", response_model=DataEnvelope[list[PersonOut]])
async def list_people(db: DbSession) -> dict[str, list[PersonOut]]:
    people = await service.list_people(db)
    return {"data": people}
