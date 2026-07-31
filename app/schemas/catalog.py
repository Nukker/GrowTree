from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import Scope


class SubjectOut(BaseModel):
    id: int
    name: str
    sort: int

    model_config = {"from_attributes": True}


class CategoryOut(BaseModel):
    id: int
    subject_id: int
    name: str
    scope: Scope
    owner_id: int | None
    sort: int
    created_at: datetime

    model_config = {"from_attributes": True}


class CategoryIn(BaseModel):
    subject_id: int
    name: str = Field(min_length=1, max_length=128)


class UnitIn(BaseModel):
    category_id: int
    name: str = Field(min_length=1, max_length=128)
    parent_unit_id: int | None = None
    sort: int = 0


class UnitUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    sort: int | None = None


class UnitOut(BaseModel):
    id: int
    category_id: int
    parent_unit_id: int | None
    name: str
    sort: int
    scope: Scope
    owner_id: int | None
    children: list["UnitOut"] = []

    model_config = {"from_attributes": True}


UnitOut.model_rebuild()
