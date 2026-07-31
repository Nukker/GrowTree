import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import Category, ContentDetail, Subject, Unit
from app.models.enums import Scope
from app.response import AppError


def list_categories(db: Session) -> list[dict]:
    """List public categories that carry content-library items, each with its
    content_type (from its details) and item count. Ordered by subject then sort.
    """
    # unit_id -> content_type for every seeded detail
    rows = db.execute(
        select(ContentDetail.unit_id, ContentDetail.content_type)
    ).all()
    if not rows:
        return []
    type_by_unit = dict(rows)

    # category_id -> (count, content_type), walking the units that have a detail
    units = db.execute(
        select(Unit.id, Unit.category_id).where(Unit.id.in_(type_by_unit.keys()))
    ).all()
    agg: dict[int, dict] = {}
    for unit_id, category_id in units:
        entry = agg.setdefault(category_id, {"count": 0, "content_type": None})
        entry["count"] += 1
        entry["content_type"] = type_by_unit[unit_id]

    if not agg:
        return []

    cats = db.scalars(
        select(Category).where(
            Category.id.in_(agg.keys()), Category.scope == Scope.public
        )
    ).all()
    subject_names = dict(db.execute(select(Subject.id, Subject.name)).all())

    out = [
        {
            "id": c.id,
            "name": c.name,
            "subject_id": c.subject_id,
            "subject_name": subject_names.get(c.subject_id, ""),
            "content_type": agg[c.id]["content_type"],
            "item_count": agg[c.id]["count"],
        }
        for c in cats
    ]
    out.sort(key=lambda x: (x["subject_id"], x["name"]))
    return out


def list_units(db: Session, category_id: int) -> list[dict]:
    """List content items (public units that have a detail) under a category."""
    detail_type = dict(
        db.execute(
            select(ContentDetail.unit_id, ContentDetail.content_type)
        ).all()
    )
    units = db.scalars(
        select(Unit)
        .where(
            Unit.category_id == category_id,
            Unit.scope == Scope.public,
            Unit.id.in_(detail_type.keys()),
        )
        .order_by(Unit.sort, Unit.id)
    ).all()
    return [
        {"id": u.id, "name": u.name, "content_type": detail_type[u.id]}
        for u in units
    ]


def get_detail(db: Session, unit_id: int) -> dict:
    """Fetch one content item with its parsed body. 404 if no detail."""
    detail = db.scalar(select(ContentDetail).where(ContentDetail.unit_id == unit_id))
    if detail is None:
        raise AppError("内容不存在", status_code=404, code=404)
    unit = db.get(Unit, unit_id)
    if unit is None:  # detail without unit shouldn't happen (FK), guard anyway
        raise AppError("内容不存在", status_code=404, code=404)
    try:
        body = json.loads(detail.body) if detail.body else {}
    except json.JSONDecodeError:
        body = {}
    return {
        "unit_id": unit.id,
        "category_id": unit.category_id,
        "name": unit.name,
        "content_type": detail.content_type,
        "body": body,
    }
