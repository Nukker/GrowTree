from pydantic import BaseModel, Field

from app.models.enums import ContentType


class PlanConfigIn(BaseModel):
    """Upsert payload for a child's daily study plan."""

    category_ids: list[int] = Field(min_length=1)
    daily_count: int = Field(ge=1, le=20)


class PlanConfigOut(BaseModel):
    category_ids: list[int]
    daily_count: int


class PlanItemOut(BaseModel):
    unit_id: int
    name: str
    content_type: ContentType
    category_id: int
    category_name: str
    done: bool


class PlanTodayOut(BaseModel):
    configured: bool
    config: PlanConfigOut | None = None
    items: list[PlanItemOut] = []
    done_count: int = 0
    total: int = 0
