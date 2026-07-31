from typing import Any

from pydantic import BaseModel

from app.models.enums import ContentType


class ContentCategoryOut(BaseModel):
    """One category card in the content-library landing page."""

    id: int
    name: str
    subject_id: int
    subject_name: str
    content_type: ContentType
    item_count: int


class ContentUnitOut(BaseModel):
    """One content item (unit) in a category listing."""

    id: int
    name: str
    content_type: ContentType


class ContentDetailOut(BaseModel):
    """A single content item with its parsed rich body."""

    unit_id: int
    category_id: int
    name: str
    content_type: ContentType
    body: dict[str, Any]
