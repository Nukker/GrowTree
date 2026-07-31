"""提醒/周报服务层. Owns per-parent reminder schedule settings and the tick
logic the scheduler drives. Reuses notify() for delivery (in-app + external
channels) and stats_service for weekly-report content. All sends are made
idempotent per (parent, type, date) via the ReminderRun ledger.
"""
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import (
    Child,
    Parent,
    Record,
    ReminderRun,
    ReminderSetting,
)
from app.models.enums import ReminderType
from app.schemas.reminder import ReminderSettingIn
from app.services import notify_service, stats_service


# ---------------- settings ----------------
def get_settings(db: Session, parent_id: int) -> ReminderSetting:
    """Fetch a parent's reminder settings, creating defaults on first access."""
    row = db.scalar(
        select(ReminderSetting).where(ReminderSetting.parent_id == parent_id)
    )
    if row is None:
        row = ReminderSetting(parent_id=parent_id)
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def update_settings(db: Session, parent_id: int, data: ReminderSettingIn) -> ReminderSetting:
    row = get_settings(db, parent_id)
    fields = data.model_dump(exclude_unset=True)
    for key, value in fields.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


# ---------------- content builders ----------------
_WEEKDAY_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def _children_of(db: Session, parent_id: int) -> list[Child]:
    return list(
        db.scalars(select(Child).where(Child.parent_id == parent_id)).all()
    )


def _child_has_record_on(db: Session, child_id: int, day: date) -> bool:
    return (
        db.scalar(
            select(Record.id).where(
                Record.child_id == child_id, Record.learn_date == day
            )
        )
        is not None
    )


def build_daily_message(db: Session, parent_id: int, today: date) -> tuple[str, str] | None:
    """A nudge listing children who have no record for `today`. Returns None if
    every child already logged something (nothing worth interrupting for)."""
    children = _children_of(db, parent_id)
    if not children:
        return None
    missing = [c for c in children if not _child_has_record_on(db, c.id, today)]
    if not missing:
        return None
    names = "、".join(c.name for c in missing)
    title = "📝 今天还没有学习记录哦"
    content = f"{names} 今天还没有打卡。花几分钟记一笔,别让成长断更～"
    return title, content


def build_weekly_message(db: Session, parent_id: int, today: date) -> tuple[str, str] | None:
    """A weekly summary over the trailing 7 days for each child. Returns None if
    the parent has no children."""
    children = _children_of(db, parent_id)
    if not children:
        return None

    start = today - timedelta(days=6)
    lines = [f"📊 成长周报({start.isoformat()} ~ {today.isoformat()})", ""]
    for c in children:
        stats = stats_service.build_stats(db, parent_id, c.id, days=7, today=today)
        ov = stats["overview"]
        streak = stats["streak"]
        lines.append(f"【{c.name}】")
        lines.append(
            f"  本周学习 {ov['active_days']} 天 · 共 {ov['total_minutes']} 分钟 · "
            f"{ov['record_count']} 条记录"
        )
        lines.append(f"  连续打卡 {streak['current']} 天(历史最长 {streak['longest']} 天)")
        if stats["subjects"]:
            parts = [f"{s['subject_name']} {s['minutes']}分钟" for s in stats["subjects"]]
            lines.append("  学科分布: " + "、".join(parts))
        else:
            lines.append("  本周暂无学习记录,新的一周加油 💪")
        lines.append("")

    title = "📊 GrowTree 成长周报"
    return title, "\n".join(lines).rstrip()


# ---------------- idempotent send ----------------
def _already_ran(db: Session, parent_id: int, rtype: ReminderType, run_date: date) -> bool:
    return (
        db.scalar(
            select(ReminderRun.id).where(
                ReminderRun.parent_id == parent_id,
                ReminderRun.reminder_type == rtype,
                ReminderRun.run_date == run_date,
            )
        )
        is not None
    )


def _mark_ran(db: Session, parent_id: int, rtype: ReminderType, run_date: date) -> None:
    db.add(ReminderRun(parent_id=parent_id, reminder_type=rtype, run_date=run_date))
    db.commit()


def send_daily(db: Session, parent_id: int, today: date, force: bool = False) -> dict | None:
    """Build and deliver the daily reminder for one parent (idempotent per day).

    Returns the per-channel notify() result, or None if skipped (already sent,
    or nothing to remind about). `force` bypasses the content skip AND the
    idempotency guard — used by the manual "send now / preview" endpoint.
    """
    if not force and _already_ran(db, parent_id, ReminderType.daily, today):
        return None
    built = build_daily_message(db, parent_id, today)
    if built is None:
        return None
    title, content = built
    result = notify_service.notify(db, parent_id, title, content)
    if not force:
        _mark_ran(db, parent_id, ReminderType.daily, today)
    return result


def send_weekly(db: Session, parent_id: int, today: date, force: bool = False) -> dict | None:
    if not force and _already_ran(db, parent_id, ReminderType.weekly, today):
        return None
    built = build_weekly_message(db, parent_id, today)
    if built is None:
        return None
    title, content = built
    result = notify_service.notify(db, parent_id, title, content)
    if not force:
        _mark_ran(db, parent_id, ReminderType.weekly, today)
    return result


# ---------------- scheduler tick ----------------
def run_tick(db: Session, now) -> dict:
    """Called once a minute by the scheduler. Fires any parent whose configured
    daily/weekly time matches the current wall-clock minute (and, for weekly,
    the configured weekday). Idempotency guards prevent double-sends.

    `now` is a datetime; injectable for testing. Returns a small summary.
    """
    hhmm = now.strftime("%H:%M")
    today = now.date()
    weekday = now.weekday()  # Mon=0 … Sun=6

    settings_rows = list(db.scalars(select(ReminderSetting)).all())
    fired = {"daily": [], "weekly": []}

    for s in settings_rows:
        if s.daily_enabled and s.daily_time == hhmm:
            res = send_daily(db, s.parent_id, today)
            if res is not None:
                fired["daily"].append(s.parent_id)
        if s.weekly_enabled and s.weekly_time == hhmm and s.weekly_weekday == weekday:
            res = send_weekly(db, s.parent_id, today)
            if res is not None:
                fired["weekly"].append(s.parent_id)

    return fired
