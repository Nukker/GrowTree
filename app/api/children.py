from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_parent
from app.models.entities import Parent
from app.response import ok
from app.schemas.child import ChildIn, ChildOut, ChildUpdate
from app.services import child_service

router = APIRouter(prefix="/api/children", tags=["children"])


def _dump(child) -> dict:
    return ChildOut.model_validate(child).model_dump(mode="json")


@router.get("")
def list_children(db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)):
    children = child_service.list_children(db, parent.id)
    return ok([_dump(c) for c in children])


@router.post("")
def create_child(
    data: ChildIn, db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    child = child_service.create_child(db, parent.id, data)
    return ok(_dump(child))


@router.put("/{child_id}")
def update_child(
    child_id: int,
    data: ChildUpdate,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    child = child_service.update_child(db, parent.id, child_id, data)
    return ok(_dump(child))


@router.delete("/{child_id}")
def delete_child(
    child_id: int, db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    child_service.delete_child(db, parent.id, child_id)
    return ok()
