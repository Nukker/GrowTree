from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Category, ChildCategory
from app.models.enums import Scope
from app.response import AppError
from app.services.child_service import get_owned_child


def list_enrolled(db: Session, parent_id: int, child_id: int) -> list[Category]:
    get_owned_child(db, parent_id, child_id)
    stmt = (
        select(Category)
        .join(ChildCategory, ChildCategory.category_id == Category.id)
        .where(ChildCategory.child_id == child_id)
        .order_by(Category.subject_id, Category.sort)
    )
    return list(db.scalars(stmt).all())


def enroll(db: Session, parent_id: int, child_id: int, category_id: int) -> None:
    get_owned_child(db, parent_id, child_id)
    category = db.get(Category, category_id)
    if category is None:
        raise AppError("大类不存在", status_code=404, code=404)
    if category.scope == Scope.private and category.owner_id != parent_id:
        raise AppError("无权使用该大类", status_code=403, code=403)

    exists = db.scalar(
        select(ChildCategory).where(
            ChildCategory.child_id == child_id, ChildCategory.category_id == category_id
        )
    )
    if exists:
        return  # idempotent
    db.add(ChildCategory(child_id=child_id, category_id=category_id))
    db.commit()


def unenroll(db: Session, parent_id: int, child_id: int, category_id: int) -> None:
    get_owned_child(db, parent_id, child_id)
    link = db.scalar(
        select(ChildCategory).where(
            ChildCategory.child_id == child_id, ChildCategory.category_id == category_id
        )
    )
    if link:
        db.delete(link)
        db.commit()
