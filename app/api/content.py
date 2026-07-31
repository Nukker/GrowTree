from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_parent
from app.models.entities import Parent
from app.response import ok
from app.schemas.content import (
    ContentCategoryOut,
    ContentDetailOut,
    ContentUnitOut,
)
from app.services import content_service

router = APIRouter(prefix="/api/content", tags=["content"])


@router.get("/categories")
def list_categories(
    db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    cats = content_service.list_categories(db)
    return ok([ContentCategoryOut.model_validate(c).model_dump(mode="json") for c in cats])


@router.get("/units")
def list_units(
    category_id: int,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    units = content_service.list_units(db, category_id)
    return ok([ContentUnitOut.model_validate(u).model_dump(mode="json") for u in units])


@router.get("/detail")
def get_detail(
    unit_id: int,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    data = content_service.get_detail(db, unit_id)
    return ok(ContentDetailOut.model_validate(data).model_dump(mode="json"))
