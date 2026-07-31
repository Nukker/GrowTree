from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_parent
from app.models.entities import Parent
from app.response import ok
from app.schemas.catalog import (
    CategoryIn,
    CategoryOut,
    SubjectOut,
    UnitIn,
    UnitUpdate,
)
from app.services import catalog_service

router = APIRouter(prefix="/api", tags=["catalog"])


@router.get("/subjects")
def list_subjects(db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)):
    subjects = catalog_service.list_subjects(db)
    return ok([SubjectOut.model_validate(s).model_dump(mode="json") for s in subjects])


@router.get("/categories")
def list_categories(
    subject_id: int | None = None,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    cats = catalog_service.list_categories(db, parent.id, subject_id)
    return ok([CategoryOut.model_validate(c).model_dump(mode="json") for c in cats])


@router.post("/categories")
def create_category(
    data: CategoryIn, db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    cat = catalog_service.create_category(db, parent.id, data)
    return ok(CategoryOut.model_validate(cat).model_dump(mode="json"))


@router.get("/units")
def list_units(
    category_id: int,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    tree = catalog_service.list_unit_tree(db, parent.id, category_id)
    return ok(tree)


@router.post("/units")
def create_unit(
    data: UnitIn, db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    unit = catalog_service.create_unit(db, parent.id, data)
    return ok({"id": unit.id, "name": unit.name, "category_id": unit.category_id})


@router.put("/units/{unit_id}")
def update_unit(
    unit_id: int,
    data: UnitUpdate,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    unit = catalog_service.update_unit(db, parent.id, unit_id, data)
    return ok({"id": unit.id, "name": unit.name})


@router.delete("/units/{unit_id}")
def delete_unit(
    unit_id: int, db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    catalog_service.delete_unit(db, parent.id, unit_id)
    return ok()
