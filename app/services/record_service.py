from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.entities import Category, Record, Unit
from app.models.enums import Scope
from app.response import AppError
from app.schemas.record import RecordIn, RecordUpdate
from app.services.child_service import get_owned_child


def _validate_category_and_unit(
    db: Session, parent_id: int, category_id: int, unit_id: int | None
) -> None:
    category = db.get(Category, category_id)
    if category is None:
        raise AppError("大类不存在", status_code=404, code=404)
    if category.scope == Scope.private and category.owner_id != parent_id:
        raise AppError("无权使用该大类", status_code=403, code=403)
    if unit_id is not None:
        unit = db.get(Unit, unit_id)
        if unit is None or unit.category_id != category_id:
            raise AppError("单元不存在或不属于该大类", status_code=404, code=404)


def create_record(db: Session, parent_id: int, data: RecordIn) -> Record:
    get_owned_child(db, parent_id, data.child_id)
    _validate_category_and_unit(db, parent_id, data.category_id, data.unit_id)
    record = Record(
        child_id=data.child_id,
        category_id=data.category_id,
        unit_id=data.unit_id,
        learn_date=data.learn_date,
        duration_min=data.duration_min,
        mastery=data.mastery,
        note=data.note,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_records(
    db: Session,
    parent_id: int,
    child_id: int,
    subject_id: int | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Record], int]:
    get_owned_child(db, parent_id, child_id)
    stmt = select(Record).where(Record.child_id == child_id)
    if subject_id is not None:
        stmt = stmt.join(Category, Category.id == Record.category_id).where(
            Category.subject_id == subject_id
        )
    stmt = stmt.order_by(desc(Record.learn_date), desc(Record.id))

    all_rows = list(db.scalars(stmt).all())
    total = len(all_rows)
    start = (page - 1) * page_size
    return all_rows[start : start + page_size], total


def _get_owned_record(db: Session, parent_id: int, record_id: int) -> Record:
    record = db.get(Record, record_id)
    if record is None:
        raise AppError("记录不存在", status_code=404, code=404)
    get_owned_child(db, parent_id, record.child_id)  # enforces ownership via child
    return record


def update_record(db: Session, parent_id: int, record_id: int, data: RecordUpdate) -> Record:
    record = _get_owned_record(db, parent_id, record_id)
    fields = data.model_dump(exclude_unset=True)
    if "unit_id" in fields:
        _validate_category_and_unit(db, parent_id, record.category_id, fields["unit_id"])
    for key, value in fields.items():
        setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record


def delete_record(db: Session, parent_id: int, record_id: int) -> None:
    record = _get_owned_record(db, parent_id, record_id)
    db.delete(record)
    db.commit()
