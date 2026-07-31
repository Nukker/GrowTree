from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.enums import Mastery, ProgressStatus


class RecordIn(BaseModel):
    child_id: int
    category_id: int
    unit_id: int | None = None
    learn_date: date
    duration_min: int = Field(ge=0, default=0)
    mastery: Mastery = Mastery.normal
    note: str | None = None


class RecordUpdate(BaseModel):
    unit_id: int | None = None
    learn_date: date | None = None
    duration_min: int | None = Field(default=None, ge=0)
    mastery: Mastery | None = None
    note: str | None = None


class RecordOut(BaseModel):
    id: int
    child_id: int
    category_id: int
    unit_id: int | None
    learn_date: date
    duration_min: int
    mastery: Mastery
    note: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ProgressIn(BaseModel):
    unit_id: int
    status: ProgressStatus
