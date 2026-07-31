from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import ChildUnitProgress, Unit
from app.models.enums import ProgressStatus
from app.response import AppError
from app.schemas.record import ProgressIn
from app.services.child_service import get_owned_child


def set_progress(db: Session, parent_id: int, child_id: int, data: ProgressIn) -> ChildUnitProgress:
    get_owned_child(db, parent_id, child_id)
    unit = db.get(Unit, data.unit_id)
    if unit is None:
        raise AppError("单元不存在", status_code=404, code=404)

    row = db.scalar(
        select(ChildUnitProgress).where(
            ChildUnitProgress.child_id == child_id,
            ChildUnitProgress.unit_id == data.unit_id,
        )
    )
    if row is None:
        row = ChildUnitProgress(child_id=child_id, unit_id=data.unit_id, status=data.status)
        db.add(row)
    else:
        row.status = data.status
    db.commit()
    db.refresh(row)
    return row


def count_done_units(db: Session, child_id: int, unit_ids: list[int]) -> int:
    if not unit_ids:
        return 0
    rows = db.scalars(
        select(ChildUnitProgress).where(
            ChildUnitProgress.child_id == child_id,
            ChildUnitProgress.unit_id.in_(unit_ids),
            ChildUnitProgress.status == ProgressStatus.done,
        )
    ).all()
    return len(list(rows))
