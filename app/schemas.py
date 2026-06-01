from __future__ import annotations

from pydantic import BaseModel


class DataEnvelope[T](BaseModel):
    data: T


class MessageResponse(BaseModel):
    message: str
