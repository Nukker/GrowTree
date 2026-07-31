from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_parent
from app.models.entities import Parent
from app.response import ok
from app.schemas.record import ProgressIn, RecordIn, RecordOut, RecordUpdate
from app.schemas.stats import StatsOut
from app.services import overview_service, progress_service, record_service, stats_service

router = APIRouter(prefix="/api", tags=["records"])


def _dump(record) -> dict:
    return RecordOut.model_validate(record).model_dump(mode="json")


@router.post("/records")
def create_record(
    data: RecordIn, db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    record = record_service.create_record(db, parent.id, data)
    return ok(_dump(record))


@router.get("/records")
def list_records(
    child_id: int,
    subject_id: int | None = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    records, total = record_service.list_records(
        db, parent.id, child_id, subject_id, page, page_size
    )
    return ok({"total": total, "page": page, "items": [_dump(r) for r in records]})


@router.put("/records/{record_id}")
def update_record(
    record_id: int,
    data: RecordUpdate,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    record = record_service.update_record(db, parent.id, record_id, data)
    return ok(_dump(record))


@router.delete("/records/{record_id}")
def delete_record(
    record_id: int, db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    record_service.delete_record(db, parent.id, record_id)
    return ok()


@router.put("/children/{child_id}/progress")
def set_progress(
    child_id: int,
    data: ProgressIn,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    row = progress_service.set_progress(db, parent.id, child_id, data)
    return ok({"unit_id": row.unit_id, "status": row.status.value})


@router.get("/children/{child_id}/overview")
def overview(
    child_id: int, db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    return ok(overview_service.build_overview(db, parent.id, child_id))


@router.get("/children/{child_id}/stats")
def stats(
    child_id: int,
    days: int | None = 30,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    """Growth report aggregation. days=7/30 for trailing windows, or omit /
    pass days<=0 for all-history."""
    window = days if (days is None or days > 0) else None
    data = stats_service.build_stats(db, parent.id, child_id, days=window)
    return ok(StatsOut.model_validate(data).model_dump(mode="json"))
