from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Child
from app.response import AppError
from app.schemas.child import ChildIn, ChildUpdate


def list_children(db: Session, parent_id: int) -> list[Child]:
    return list(
        db.scalars(
            select(Child).where(Child.parent_id == parent_id).order_by(Child.created_at)
        ).all()
    )


def get_owned_child(db: Session, parent_id: int, child_id: int) -> Child:
    """Fetch a child, enforcing that it belongs to the given parent."""
    child = db.get(Child, child_id)
    if child is None or child.parent_id != parent_id:
        raise AppError("孩子不存在", status_code=404, code=404)
    return child


def create_child(db: Session, parent_id: int, data: ChildIn) -> Child:
    child = Child(
        parent_id=parent_id, name=data.name, birthday=data.birthday, avatar=data.avatar
    )
    db.add(child)
    db.commit()
    db.refresh(child)
    return child


def update_child(db: Session, parent_id: int, child_id: int, data: ChildUpdate) -> Child:
    child = get_owned_child(db, parent_id, child_id)
    fields = data.model_dump(exclude_unset=True)
    for key, value in fields.items():
        setattr(child, key, value)
    db.commit()
    db.refresh(child)
    return child


def delete_child(db: Session, parent_id: int, child_id: int) -> None:
    child = get_owned_child(db, parent_id, child_id)
    db.delete(child)
    db.commit()
