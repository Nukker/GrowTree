from datetime import date, datetime

from pydantic import BaseModel, Field


class ChildIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    birthday: date | None = None
    avatar: str | None = None


class ChildUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    birthday: date | None = None
    avatar: str | None = None


class ChildOut(BaseModel):
    id: int
    name: str
    birthday: date | None
    avatar: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
