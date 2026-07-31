from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Category, ChildCategory, Record, Subject, Unit
from app.services.child_service import get_owned_child
from app.services.progress_service import count_done_units


def build_overview(db: Session, parent_id: int, child_id: int) -> list[dict]:
    """Home-page aggregation: for each subject, list the child's enrolled
    categories with {recent learn date, total minutes, completion %}.

    Completion % is null for categories without any units (falls back to a
    running tally instead of a percentage).
    """
    get_owned_child(db, parent_id, child_id)

    # Enrolled categories for this child.
    enrolled = list(
        db.scalars(
            select(Category)
            .join(ChildCategory, ChildCategory.category_id == Category.id)
            .where(ChildCategory.child_id == child_id)
            .order_by(Category.subject_id, Category.sort)
        ).all()
    )

    subjects = {s.id: s for s in db.scalars(select(Subject).order_by(Subject.sort)).all()}
    grouped: dict[int, dict] = {}

    for cat in enrolled:
        # Records for this child + category.
        records = list(
            db.scalars(
                select(Record).where(
                    Record.child_id == child_id, Record.category_id == cat.id
                )
            ).all()
        )
        total_minutes = sum(r.duration_min for r in records)
        recent_date = max((r.learn_date for r in records), default=None)

        # Completion: count of units under this category.
        unit_ids = list(
            db.scalars(select(Unit.id).where(Unit.category_id == cat.id)).all()
        )
        if unit_ids:
            done = count_done_units(db, child_id, unit_ids)
            completion = round(done / len(unit_ids) * 100, 1)
        else:
            done = 0
            completion = None  # flow-log mode, no percentage

        cat_entry = {
            "category_id": cat.id,
            "category_name": cat.name,
            "recent_learn_date": recent_date.isoformat() if recent_date else None,
            "total_minutes": total_minutes,
            "unit_total": len(unit_ids),
            "unit_done": done,
            "completion_percent": completion,
        }

        subject = subjects.get(cat.subject_id)
        if subject.id not in grouped:
            grouped[subject.id] = {
                "subject_id": subject.id,
                "subject_name": subject.name,
                "categories": [],
            }
        grouped[subject.id]["categories"].append(cat_entry)

    # Return subjects in seed order, only those with enrolled categories.
    return [grouped[sid] for sid in sorted(grouped, key=lambda x: subjects[x].sort)]
