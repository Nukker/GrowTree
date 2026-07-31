"""In-process scheduler for reminders and the weekly report.

Uses APScheduler's BackgroundScheduler with a single cron job that fires once a
minute. Each tick opens its own DB session and delegates to reminder_service,
which owns the matching + idempotency logic. Keeping the schedule check in the
DB (not in APScheduler jobs) means a restart loses no state: settings live in
`reminder_setting`, dedup lives in `reminder_run`.
"""
import logging
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler

from app.db import SessionLocal
from app.services import reminder_service

logger = logging.getLogger("growtree.scheduler")

_scheduler: BackgroundScheduler | None = None


def _minute_tick() -> None:
    db = SessionLocal()
    try:
        fired = reminder_service.run_tick(db, datetime.now())
        if fired["daily"] or fired["weekly"]:
            logger.info("reminder tick fired: %s", fired)
    except Exception:  # noqa: BLE001 — a tick must never crash the scheduler thread
        logger.exception("reminder tick failed")
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    # Fire at the top of every minute; coalesce missed runs into one.
    scheduler.add_job(
        _minute_tick,
        "cron",
        second=0,
        id="reminder_minute_tick",
        coalesce=True,
        max_instances=1,
        replace_existing=True,
    )
    scheduler.start()
    _scheduler = scheduler
    logger.info("reminder scheduler started")
    return scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
