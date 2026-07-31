from datetime import date, timedelta

import pytest

from app.services.stats_service import _compute_streak


# ---- streak unit tests (pure function, no DB) ----

def test_streak_empty():
    assert _compute_streak(set(), date(2024, 1, 10)) == (0, 0)


def test_streak_current_includes_today():
    days = {date(2024, 1, 8), date(2024, 1, 9), date(2024, 1, 10)}
    assert _compute_streak(days, date(2024, 1, 10)) == (3, 3)


def test_streak_survives_missing_today_if_yesterday_present():
    # Today has no record yet, but yesterday does → streak still counts.
    days = {date(2024, 1, 8), date(2024, 1, 9)}
    current, longest = _compute_streak(days, date(2024, 1, 10))
    assert current == 2
    assert longest == 2


def test_streak_broken_when_gap_before_today():
    # Last record was 3 days ago → current streak is 0, longest preserved.
    days = {date(2024, 1, 1), date(2024, 1, 2), date(2024, 1, 3)}
    current, longest = _compute_streak(days, date(2024, 1, 10))
    assert current == 0
    assert longest == 3


def test_streak_longest_from_history_not_current():
    days = {
        # a 4-day run in the past
        date(2024, 1, 1), date(2024, 1, 2), date(2024, 1, 3), date(2024, 1, 4),
        # a 2-day run ending today
        date(2024, 1, 9), date(2024, 1, 10),
    }
    current, longest = _compute_streak(days, date(2024, 1, 10))
    assert current == 2
    assert longest == 4


# ---- API integration tests ----

@pytest.fixture
def ctx(auth_client):
    client, _ = auth_client
    subjects = {s["name"]: s["id"] for s in client.get("/api/subjects").json()["data"]}
    eng = client.post(
        "/api/categories", json={"subject_id": subjects["英语"], "name": "自建英语"}
    ).json()["data"]
    math = client.post(
        "/api/categories", json={"subject_id": subjects["数学"], "name": "自建数学"}
    ).json()["data"]
    child = client.post("/api/children", json={"name": "小明"}).json()["data"]
    return client, {
        "child": child["id"],
        "eng_cat": eng["id"],
        "math_cat": math["id"],
        "english": subjects["英语"],
        "math": subjects["数学"],
    }


def _add(client, child, cat, learn_date, minutes, mastery="normal"):
    return client.post(
        "/api/records",
        json={
            "child_id": child,
            "category_id": cat,
            "learn_date": learn_date,
            "duration_min": minutes,
            "mastery": mastery,
        },
    )


def test_stats_empty_child(ctx):
    client, ids = ctx
    data = client.get(f"/api/children/{ids['child']}/stats").json()["data"]
    assert data["overview"]["total_minutes"] == 0
    assert data["overview"]["active_days"] == 0
    assert data["overview"]["avg_minutes_per_day"] == 0
    assert data["streak"] == {"current": 0, "longest": 0}
    assert data["subjects"] == []
    assert data["mastery"] == {"good": 0, "normal": 0, "review": 0}


def test_stats_overview_and_subjects(ctx):
    client, ids = ctx
    today = date.today()
    d1 = today.isoformat()
    d2 = (today - timedelta(days=1)).isoformat()
    _add(client, ids["child"], ids["eng_cat"], d1, 30, "good")
    _add(client, ids["child"], ids["math_cat"], d1, 10, "review")
    _add(client, ids["child"], ids["eng_cat"], d2, 20, "normal")

    data = client.get(f"/api/children/{ids['child']}/stats?days=30").json()["data"]
    ov = data["overview"]
    assert ov["total_minutes"] == 60
    assert ov["record_count"] == 3
    assert ov["active_days"] == 2
    assert ov["avg_minutes_per_day"] == 30.0

    # subjects sorted by seed order; English 50, Math 10
    subj = {s["subject_name"]: s for s in data["subjects"]}
    assert subj["英语"]["minutes"] == 50
    assert subj["英语"]["percent"] == pytest.approx(83.3, abs=0.1)
    assert subj["数学"]["minutes"] == 10

    assert data["mastery"] == {"good": 1, "normal": 1, "review": 1}


def test_stats_daily_trend_zero_filled(ctx):
    client, ids = ctx
    today = date.today()
    _add(client, ids["child"], ids["eng_cat"], today.isoformat(), 25)
    data = client.get(f"/api/children/{ids['child']}/stats?days=7").json()["data"]
    trend = data["daily_trend"]
    assert len(trend) == 7  # zero-filled continuous window
    assert trend[-1]["date"] == today.isoformat()
    assert trend[-1]["minutes"] == 25
    assert trend[0]["minutes"] == 0


def test_stats_window_excludes_old_records(ctx):
    client, ids = ctx
    today = date.today()
    old = (today - timedelta(days=40)).isoformat()
    recent = today.isoformat()
    _add(client, ids["child"], ids["eng_cat"], old, 100)
    _add(client, ids["child"], ids["eng_cat"], recent, 20)

    d7 = client.get(f"/api/children/{ids['child']}/stats?days=7").json()["data"]
    assert d7["overview"]["total_minutes"] == 20

    all_data = client.get(f"/api/children/{ids['child']}/stats?days=0").json()["data"]
    assert all_data["overview"]["total_minutes"] == 120
    assert all_data["range_days"] is None


def test_stats_ownership_enforced(client):
    a = client.post(
        "/api/auth/register", json={"account": "sa@t.com", "password": "pw123456"}
    ).json()["data"]
    client.headers.update({"Authorization": f"Bearer {a['token']}"})
    child = client.post("/api/children", json={"name": "A娃"}).json()["data"]

    b = client.post(
        "/api/auth/register", json={"account": "sb@t.com", "password": "pw123456"}
    ).json()["data"]
    client.headers.update({"Authorization": f"Bearer {b['token']}"})
    assert client.get(f"/api/children/{child['id']}/stats").status_code == 404
