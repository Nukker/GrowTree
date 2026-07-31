from fastapi import APIRouter, Body, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_parent
from app.models.entities import Parent
from app.response import ok
from app.schemas.catalog import CategoryOut
from app.services import enrollment_service

router = APIRouter(prefix="/api/children", tags=["enrollment"])


@router.get("/{child_id}/categories")
def list_enrolled(
    child_id: int, db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    cats = enrollment_service.list_enrolled(db, parent.id, child_id)
    return ok([CategoryOut.model_validate(c).model_dump(mode="json") for c in cats])


@router.post("/{child_id}/categories")
def enroll(
    child_id: int,
    category_id: int = Body(..., embed=True),
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    enrollment_service.enroll(db, parent.id, child_id, category_id)
    return ok()


@router.delete("/{child_id}/categories/{category_id}")
def unenroll(
    child_id: int,
    category_id: int,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    enrollment_service.unenroll(db, parent.id, child_id, category_id)
    return ok()
