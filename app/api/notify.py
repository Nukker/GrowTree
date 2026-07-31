from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_parent
from app.models.entities import Parent
from app.response import ok
from app.schemas.notify import (
    ChannelConfigIn,
    NotificationOut,
    TestSendIn,
)
from app.schemas.reminder import (
    ReminderSettingIn,
    ReminderSettingOut,
    ReminderTriggerIn,
)
from app.services import notify_service, reminder_service

router = APIRouter(prefix="/api/notify", tags=["notify"])


# ---- channels ----
@router.get("/channels")
def list_channels(
    db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    return ok(notify_service.list_channels(db, parent.id))


@router.put("/channels")
def upsert_channel(
    data: ChannelConfigIn,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    return ok(notify_service.upsert_channel(db, parent.id, data))


@router.post("/test")
def test_send(
    data: TestSendIn,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    return ok(notify_service.test_send(db, parent.id, data.channel_type))


# ---- message center ----
@router.get("/messages")
def list_messages(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    rows, total = notify_service.list_notifications(db, parent.id, page, page_size)
    items = [NotificationOut.model_validate(r).model_dump(mode="json") for r in rows]
    return ok({"total": total, "page": page, "items": items})


@router.get("/messages/unread_count")
def unread_count(
    db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    return ok({"count": notify_service.unread_count(db, parent.id)})


@router.put("/messages/{notification_id}/read")
def mark_read(
    notification_id: int,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    notify_service.mark_read(db, parent.id, notification_id)
    return ok()


@router.put("/messages/read_all")
def mark_all_read(
    db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    n = notify_service.mark_all_read(db, parent.id)
    return ok({"marked": n})


# ---- reminder settings & manual trigger ----
@router.get("/reminder-settings")
def get_reminder_settings(
    db: Session = Depends(get_db), parent: Parent = Depends(get_current_parent)
):
    row = reminder_service.get_settings(db, parent.id)
    return ok(ReminderSettingOut.model_validate(row).model_dump(mode="json"))


@router.put("/reminder-settings")
def update_reminder_settings(
    data: ReminderSettingIn,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    row = reminder_service.update_settings(db, parent.id, data)
    return ok(ReminderSettingOut.model_validate(row).model_dump(mode="json"))


@router.post("/reminder-send-now")
def reminder_send_now(
    data: ReminderTriggerIn,
    db: Session = Depends(get_db),
    parent: Parent = Depends(get_current_parent),
):
    """Build and send a reminder immediately (force=True: ignores schedule and
    the once-per-day guard). Returns the per-channel result, or a skipped flag
    when there's nothing to send (e.g. daily with no children / all logged)."""
    from app.models.enums import ReminderType

    today = date.today()
    if data.reminder_type == ReminderType.daily:
        result = reminder_service.send_daily(db, parent.id, today, force=True)
    else:
        result = reminder_service.send_weekly(db, parent.id, today, force=True)
    if result is None:
        return ok({"skipped": True})
    return ok({"skipped": False, "result": result})
