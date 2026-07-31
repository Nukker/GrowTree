from datetime import date, datetime, timedelta

import pytest

from app.models.entities import Child, Notification, Parent, Record, ReminderRun
from app.models.enums import Mastery, ReminderType
from app.schemas.reminder import ReminderSettingIn
from app.services import reminder_service


# ---- helpers ----
def _mk_parent(db, account="r@t.com"):
    p = Parent(account=account, password_hash="x", nickname="家长")
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def _mk_child(db, parent_id, name="小明"):
    c = Child(parent_id=parent_id, name=name)
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


def _mk_record(db, child_id, learn_date, minutes=20):
    # category_id references a seeded category is not required for reminder tests;
    # use a dummy positive id since stats groups by category→subject defensively.
    r = Record(
        child_id=child_id,
        category_id=1,
        learn_date=learn_date,
        duration_min=minutes,
        mastery=Mastery.normal,
    )
    db.add(r)
    db.commit()
    return r


def _unread_titles(db, parent_id):
    return [
        n.title
        for n in db.query(Notification).filter(Notification.parent_id == parent_id).all()
    ]


# ---- settings ----
def test_settings_defaults_created(db):
    p = _mk_parent(db)
    s = reminder_service.get_settings(db, p.id)
    assert s.daily_enabled is False
    assert s.daily_time == "20:00"
    assert s.weekly_weekday == 0
    assert s.weekly_time == "09:00"


def test_settings_partial_update(db):
    p = _mk_parent(db)
    reminder_service.update_settings(
        db, p.id, ReminderSettingIn(daily_enabled=True, daily_time="21:30")
    )
    s = reminder_service.get_settings(db, p.id)
    assert s.daily_enabled is True
    assert s.daily_time == "21:30"
    # weekly untouched
    assert s.weekly_enabled is False


def test_settings_time_validation():
    with pytest.raises(ValueError):
        ReminderSettingIn(daily_time="25:00")


# ---- daily content ----
def test_daily_message_none_when_no_children(db):
    p = _mk_parent(db)
    assert reminder_service.build_daily_message(db, p.id, date(2024, 1, 10)) is None


def test_daily_message_none_when_all_logged(db):
    p = _mk_parent(db)
    c = _mk_child(db, p.id)
    today = date(2024, 1, 10)
    _mk_record(db, c.id, today)
    assert reminder_service.build_daily_message(db, p.id, today) is None


def test_daily_message_lists_missing_child(db):
    p = _mk_parent(db)
    _mk_child(db, p.id, "小明")
    today = date(2024, 1, 10)
    built = reminder_service.build_daily_message(db, p.id, today)
    assert built is not None
    title, content = built
    assert "小明" in content


# ---- daily send idempotency ----
def test_send_daily_creates_in_app_and_is_idempotent(db):
    p = _mk_parent(db)
    _mk_child(db, p.id, "小明")
    today = date(2024, 1, 10)

    res1 = reminder_service.send_daily(db, p.id, today)
    assert res1 is not None and res1.get("in_app") == "success"
    assert len(_unread_titles(db, p.id)) == 1

    # second call same day → skipped by the ReminderRun guard
    res2 = reminder_service.send_daily(db, p.id, today)
    assert res2 is None
    assert len(_unread_titles(db, p.id)) == 1

    runs = db.query(ReminderRun).filter(ReminderRun.parent_id == p.id).all()
    assert len(runs) == 1
    assert runs[0].reminder_type == ReminderType.daily


def test_send_daily_force_bypasses_guard(db):
    p = _mk_parent(db)
    _mk_child(db, p.id, "小明")
    today = date(2024, 1, 10)
    reminder_service.send_daily(db, p.id, today)
    # force resends even though already ran, and does NOT create a run row
    res = reminder_service.send_daily(db, p.id, today, force=True)
    assert res is not None
    assert len(_unread_titles(db, p.id)) == 2
    assert db.query(ReminderRun).filter(ReminderRun.parent_id == p.id).count() == 1


# ---- weekly content ----
def test_weekly_message_summarizes(db):
    p = _mk_parent(db)
    c = _mk_child(db, p.id, "小明")
    today = date(2024, 1, 10)
    _mk_record(db, c.id, today, minutes=30)
    _mk_record(db, c.id, today - timedelta(days=1), minutes=15)
    built = reminder_service.build_weekly_message(db, p.id, today)
    assert built is not None
    title, content = built
    assert "成长周报" in content
    assert "小明" in content
    assert "45 分钟" in content  # 30 + 15 over the trailing week


# ---- scheduler tick matching ----
def test_run_tick_fires_daily_at_matching_minute(db):
    p = _mk_parent(db)
    _mk_child(db, p.id, "小明")
    reminder_service.update_settings(
        db, p.id, ReminderSettingIn(daily_enabled=True, daily_time="20:00")
    )
    # non-matching minute → nothing
    fired = reminder_service.run_tick(db, datetime(2024, 1, 10, 19, 59))
    assert fired["daily"] == []
    # matching minute → fires
    fired = reminder_service.run_tick(db, datetime(2024, 1, 10, 20, 0))
    assert p.id in fired["daily"]
    # same minute again → guard prevents a second send
    fired = reminder_service.run_tick(db, datetime(2024, 1, 10, 20, 0))
    assert fired["daily"] == []


def test_run_tick_weekly_requires_weekday_match(db):
    p = _mk_parent(db)
    _mk_child(db, p.id, "小明")
    reminder_service.update_settings(
        db,
        p.id,
        ReminderSettingIn(weekly_enabled=True, weekly_time="09:00", weekly_weekday=0),
    )
    # 2024-01-09 is a Tuesday (weekday=1) → no fire despite time match
    fired = reminder_service.run_tick(db, datetime(2024, 1, 9, 9, 0))
    assert fired["weekly"] == []
    # 2024-01-08 is a Monday (weekday=0) → fires
    fired = reminder_service.run_tick(db, datetime(2024, 1, 8, 9, 0))
    assert p.id in fired["weekly"]


def test_run_tick_disabled_does_not_fire(db):
    p = _mk_parent(db)
    _mk_child(db, p.id, "小明")
    # daily_enabled defaults False
    reminder_service.get_settings(db, p.id)
    fired = reminder_service.run_tick(db, datetime(2024, 1, 10, 20, 0))
    assert fired["daily"] == []


# ---- API ----
def test_reminder_settings_api_roundtrip(auth_client):
    client, _ = auth_client
    got = client.get("/api/notify/reminder-settings").json()["data"]
    assert got["daily_time"] == "20:00"

    client.put(
        "/api/notify/reminder-settings",
        json={"daily_enabled": True, "weekly_enabled": True, "weekly_weekday": 2},
    )
    got = client.get("/api/notify/reminder-settings").json()["data"]
    assert got["daily_enabled"] is True
    assert got["weekly_enabled"] is True
    assert got["weekly_weekday"] == 2


def test_reminder_send_now_skipped_without_children(auth_client):
    client, _ = auth_client
    res = client.post(
        "/api/notify/reminder-send-now", json={"reminder_type": "daily"}
    ).json()["data"]
    assert res["skipped"] is True


def test_reminder_send_now_delivers_with_child(auth_client):
    client, _ = auth_client
    client.post("/api/children", json={"name": "小红"})
    res = client.post(
        "/api/notify/reminder-send-now", json={"reminder_type": "daily"}
    ).json()["data"]
    assert res["skipped"] is False
    # in-app message landed
    msgs = client.get("/api/notify/messages").json()["data"]
    assert msgs["total"] == 1
