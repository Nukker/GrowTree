from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_parent
from app.models.entities import Parent
from app.response import ok
from app.schemas.plan import PlanConfigIn, PlanTodayOut
from app.services import plan_service

router = APIRouter(prefix="/api/plan", tags=["plan"])


@router.get("/today")
def get_today(
    child_id: int,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    data = plan_service.today_plan(db, parent.id, child_id)
    return ok(PlanTodayOut.model_validate(data).model_dump(mode="json"))


@router.put("")
def save_plan(
    child_id: int,
    data: PlanConfigIn,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    plan_service.save_config(db, parent.id, child_id, data)
    result = plan_service.today_plan(db, parent.id, child_id)
    return ok(PlanTodayOut.model_validate(result).model_dump(mode="json"))
