from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.person import Person


async def list_people(db: AsyncSession) -> list[Person]:
    result = await db.execute(select(Person).order_by(Person.id.asc()))
    return list(result.scalars())
