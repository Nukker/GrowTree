from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import Category, Record, Subject
from app.models.enums import Mastery
from app.services.child_service import get_owned_child


def _compute_streak(active_dates: set[date], today: date) -> tuple[int, int]:
    """Return (current_streak, longest_streak) over a set of days that have
    at least one learning record.

    Current streak counts back from today; it stays alive if the child learned
    today OR yesterday (a not-yet-recorded today shouldn't zero the streak),
    then walks backwards while consecutive days are present.
    """
    if not active_dates:
        return 0, 0

    # Longest run anywhere in history.
    longest = 0
    run = 0
    prev: date | None = None
    for d in sorted(active_dates):
        if prev is not None and (d - prev).days == 1:
            run += 1
        else:
            run = 1
        longest = max(longest, run)
        prev = d

    # Current run, anchored at today (or yesterday if today has no record yet).
    if today in active_dates:
        anchor = today
    elif (today - timedelta(days=1)) in active_dates:
        anchor = today - timedelta(days=1)
    else:
        return 0, longest

    current = 0
    cursor = anchor
    while cursor in active_dates:
        current += 1
        cursor -= timedelta(days=1)

    return current, longest


def build_stats(
    db: Session,
    parent_id: int,
    child_id: int,
    days: int | None = 30,
    today: date | None = None,
) -> dict:
    """Aggregate learning stats for one child over a trailing window.

    days=None means "all history". `today` is injectable for testing.
    """
    get_owned_child(db, parent_id, child_id)
    today = today or date.today()

    # Window bounds. start_date is None-able only in the all-history empty case.
    if days is not None:
        start_date = today - timedelta(days=days - 1)
    else:
        start_date = db.scalar(
            select(func.min(Record.learn_date)).where(Record.child_id == child_id)
        )

    stmt = select(Record).where(Record.child_id == child_id)
    if days is not None:
        stmt = stmt.where(Record.learn_date >= start_date, Record.learn_date <= today)
    records = list(db.scalars(stmt).all())

    total_minutes = sum(r.duration_min for r in records)
    active_dates = {r.learn_date for r in records}
    active_days = len(active_dates)
    avg = round(total_minutes / active_days, 1) if active_days else 0.0

    # Streak is computed over ALL history so "longest" is meaningful even when
    # a short window is selected; current streak anchors at today regardless.
    all_dates = set(
        db.scalars(
            select(Record.learn_date).where(Record.child_id == child_id).distinct()
        ).all()
    )
    current_streak, longest_streak = _compute_streak(all_dates, today)

    # Subject breakdown by minutes (within window).
    subject_minutes: dict[int, int] = {}
    cat_subject = dict(db.execute(select(Category.id, Category.subject_id)).all())
    for r in records:
        sid = cat_subject.get(r.category_id)
        if sid is not None:
            subject_minutes[sid] = subject_minutes.get(sid, 0) + r.duration_min

    subjects = {s.id: s for s in db.scalars(select(Subject).order_by(Subject.sort)).all()}
    subject_slices = []
    for sid in sorted(subject_minutes, key=lambda x: subjects[x].sort if x in subjects else 0):
        mins = subject_minutes[sid]
        subject_slices.append(
            {
                "subject_id": sid,
                "subject_name": subjects[sid].name if sid in subjects else "未知",
                "minutes": mins,
                "percent": round(mins / total_minutes * 100, 1) if total_minutes else 0.0,
            }
        )

    # Daily trend. For a bounded window, emit every day (0-filled) so the chart
    # has a continuous x-axis. For all-history, only emit days with data.
    per_day: dict[date, int] = {}
    for r in records:
        per_day[r.learn_date] = per_day.get(r.learn_date, 0) + r.duration_min

    daily_trend = []
    if days is not None:
        cursor = start_date
        while cursor <= today:
            daily_trend.append({"date": cursor, "minutes": per_day.get(cursor, 0)})
            cursor += timedelta(days=1)
    else:
        for d in sorted(per_day):
            daily_trend.append({"date": d, "minutes": per_day[d]})

    # Mastery distribution.
    mastery = {"good": 0, "normal": 0, "review": 0}
    for r in records:
        key = r.mastery.value if isinstance(r.mastery, Mastery) else r.mastery
        if key in mastery:
            mastery[key] += 1

    return {
        "range_days": days,
        "start_date": start_date,
        "end_date": today,
        "overview": {
            "total_minutes": total_minutes,
            "record_count": len(records),
            "active_days": active_days,
            "avg_minutes_per_day": avg,
        },
        "streak": {"current": current_streak, "longest": longest_streak},
        "subjects": subject_slices,
        "daily_trend": daily_trend,
        "mastery": mastery,
    }
