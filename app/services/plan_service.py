import json
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Category, ChildPlan, ContentDetail, Record, Unit
from app.models.enums import Scope
from app.response import AppError
from app.schemas.plan import PlanConfigIn
from app.services.child_service import get_owned_child


def _content_category_ids(db: Session) -> set[int]:
    """Public categories that carry content-library items (have a detail)."""
    unit_ids = list(db.scalars(select(ContentDetail.unit_id)).all())
    if not unit_ids:
        return set()
    rows = db.execute(
        select(Unit.category_id)
        .join(Category, Category.id == Unit.category_id)
        .where(Unit.id.in_(unit_ids), Category.scope == Scope.public)
    ).all()
    return {cid for (cid,) in rows}


def save_config(db: Session, parent_id: int, child_id: int, data: PlanConfigIn) -> ChildPlan:
    get_owned_child(db, parent_id, child_id)

    valid = _content_category_ids(db)
    for cid in data.category_ids:
        if cid not in valid:
            raise AppError("所选大类不在内容库中", status_code=400, code=400)

    # De-dup while preserving order.
    seen: list[int] = []
    for cid in data.category_ids:
        if cid not in seen:
            seen.append(cid)

    row = db.scalar(select(ChildPlan).where(ChildPlan.child_id == child_id))
    if row is None:
        row = ChildPlan(child_id=child_id)
        db.add(row)
    row.category_ids = json.dumps(seen)
    row.daily_count = data.daily_count
    db.commit()
    db.refresh(row)
    return row


def _pool_for_category(db: Session, category_id: int) -> list[Unit]:
    """Content units under a category (public + has a detail), ordered."""
    detail_ids = set(db.scalars(select(ContentDetail.unit_id)).all())
    if not detail_ids:
        return []
    units = db.scalars(
        select(Unit)
        .where(
            Unit.category_id == category_id,
            Unit.scope == Scope.public,
            Unit.id.in_(detail_ids),
        )
        .order_by(Unit.sort, Unit.id)
    ).all()
    return list(units)


def _interleave(pools: list[list[Unit]]) -> list[Unit]:
    """Round-robin merge several ordered pools into one balanced sequence."""
    out: list[Unit] = []
    i = 0
    while True:
        added = False
        for pool in pools:
            if i < len(pool):
                out.append(pool[i])
                added = True
        if not added:
            break
        i += 1
    return out


def today_plan(db: Session, parent_id: int, child_id: int, today: date | None = None) -> dict:
    get_owned_child(db, parent_id, child_id)
    today = today or date.today()

    plan = db.scalar(select(ChildPlan).where(ChildPlan.child_id == child_id))
    if plan is None:
        return {"configured": False, "config": None, "items": [], "done_count": 0, "total": 0}

    try:
        category_ids = json.loads(plan.category_ids) if plan.category_ids else []
    except json.JSONDecodeError:
        category_ids = []

    # Ordered content pool per category, then interleaved for balance.
    pools = [_pool_for_category(db, cid) for cid in category_ids]
    pool = _interleave([p for p in pools if p])

    # "Learned" is derived purely from records (creating a record doesn't touch
    # ChildUnitProgress). Split by date so today's plan stays stable within the day.
    learned_before = set(
        db.scalars(
            select(Record.unit_id).where(
                Record.child_id == child_id,
                Record.unit_id.is_not(None),
                Record.learn_date < today,
            )
        ).all()
    )
    learned_today = set(
        db.scalars(
            select(Record.unit_id).where(
                Record.child_id == child_id,
                Record.unit_id.is_not(None),
                Record.learn_date == today,
            )
        ).all()
    )

    # Yesterday-and-earlier learned items auto-advance out of the candidate pool.
    candidates = [u for u in pool if u.id not in learned_before]
    chosen = candidates[: plan.daily_count]

    cat_names = dict(db.execute(select(Category.id, Category.name)).all())
    detail_type = dict(db.execute(select(ContentDetail.unit_id, ContentDetail.content_type)).all())

    items = []
    done_count = 0
    for u in chosen:
        done = u.id in learned_today
        if done:
            done_count += 1
        items.append(
            {
                "unit_id": u.id,
                "name": u.name,
                "content_type": detail_type.get(u.id),
                "category_id": u.category_id,
                "category_name": cat_names.get(u.category_id, ""),
                "done": done,
            }
        )

    return {
        "configured": True,
        "config": {"category_ids": category_ids, "daily_count": plan.daily_count},
        "items": items,
        "done_count": done_count,
        "total": len(items),
    }
