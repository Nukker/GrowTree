from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.entities import Category, Subject, Unit
from app.models.enums import Scope
from app.response import AppError
from app.schemas.catalog import CategoryIn, UnitIn, UnitUpdate


# ---- subjects ----
def list_subjects(db: Session) -> list[Subject]:
    return list(db.scalars(select(Subject).order_by(Subject.sort)).all())


# ---- categories ----
def list_categories(db: Session, parent_id: int, subject_id: int | None) -> list[Category]:
    """Visible categories = public OR owned by this parent."""
    stmt = select(Category).where(
        or_(Category.scope == Scope.public, Category.owner_id == parent_id)
    )
    if subject_id is not None:
        stmt = stmt.where(Category.subject_id == subject_id)
    stmt = stmt.order_by(Category.subject_id, Category.sort, Category.id)
    return list(db.scalars(stmt).all())


def create_category(db: Session, parent_id: int, data: CategoryIn) -> Category:
    subject = db.get(Subject, data.subject_id)
    if subject is None:
        raise AppError("学科不存在", status_code=404, code=404)
    category = Category(
        subject_id=data.subject_id,
        name=data.name,
        scope=Scope.private,
        owner_id=parent_id,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def _get_visible_category(db: Session, parent_id: int, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise AppError("大类不存在", status_code=404, code=404)
    if category.scope == Scope.private and category.owner_id != parent_id:
        raise AppError("无权访问该大类", status_code=403, code=403)
    return category


# ---- units ----
def list_unit_tree(db: Session, parent_id: int, category_id: int) -> list[Unit]:
    """Return top-level units (parent_unit_id is None) of a visible category.

    Nested children are exposed via the ORM `children` relationship, assembled
    below into a tree. Only units visible to this parent are included.
    """
    _get_visible_category(db, parent_id, category_id)
    units = list(
        db.scalars(
            select(Unit)
            .where(
                Unit.category_id == category_id,
                or_(Unit.scope == Scope.public, Unit.owner_id == parent_id),
            )
            .order_by(Unit.sort, Unit.id)
        ).all()
    )
    return _build_tree(units)


def _build_tree(units: list[Unit]) -> list[dict]:
    """Assemble a flat unit list into nested dicts (parent -> children)."""
    from app.schemas.catalog import UnitOut

    by_id = {u.id: UnitOut.model_validate(u).model_dump(mode="json") for u in units}
    for d in by_id.values():
        d["children"] = []
    roots = []
    for u in units:
        node = by_id[u.id]
        if u.parent_unit_id and u.parent_unit_id in by_id:
            by_id[u.parent_unit_id]["children"].append(node)
        else:
            roots.append(node)
    return roots


def create_unit(db: Session, parent_id: int, data: UnitIn) -> Unit:
    category = _get_visible_category(db, parent_id, data.category_id)
    if data.parent_unit_id is not None:
        parent_unit = db.get(Unit, data.parent_unit_id)
        if parent_unit is None or parent_unit.category_id != category.id:
            raise AppError("父单元不存在", status_code=404, code=404)
    # A unit added to a public category by a user is still that user's private extension.
    unit = Unit(
        category_id=data.category_id,
        parent_unit_id=data.parent_unit_id,
        name=data.name,
        sort=data.sort,
        scope=Scope.private,
        owner_id=parent_id,
    )
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return unit


def _get_owned_unit(db: Session, parent_id: int, unit_id: int) -> Unit:
    unit = db.get(Unit, unit_id)
    if unit is None:
        raise AppError("单元不存在", status_code=404, code=404)
    if unit.scope == Scope.public or unit.owner_id != parent_id:
        raise AppError("无权修改该单元", status_code=403, code=403)
    return unit


def update_unit(db: Session, parent_id: int, unit_id: int, data: UnitUpdate) -> Unit:
    unit = _get_owned_unit(db, parent_id, unit_id)
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(unit, key, value)
    db.commit()
    db.refresh(unit)
    return unit


def delete_unit(db: Session, parent_id: int, unit_id: int) -> None:
    unit = _get_owned_unit(db, parent_id, unit_id)
    db.delete(unit)
    db.commit()
