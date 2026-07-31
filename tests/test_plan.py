import pytest


@pytest.fixture
def plan_client(auth_client):
    """auth_client + a child + handy content category ids (古诗, 生字)."""
    client, _ = auth_client
    child = client.post("/api/children", json={"name": "小明"}).json()["data"]
    cats = client.get("/api/content/categories").json()["data"]
    poem = next(c for c in cats if c["name"] == "古诗")
    char = next(c for c in cats if c["name"] == "生字")
    return client, child, poem, char


def _learn(client, child_id, cat_id, unit_id, learn_date, minutes=10):
    return client.post(
        "/api/records",
        json={
            "child_id": child_id,
            "category_id": cat_id,
            "unit_id": unit_id,
            "learn_date": learn_date,
            "duration_min": minutes,
            "mastery": "normal",
        },
    )


# ---- unconfigured ----
def test_today_unconfigured(plan_client):
    client, child, _, _ = plan_client
    data = client.get("/api/plan/today", params={"child_id": child["id"]}).json()["data"]
    assert data["configured"] is False
    assert data["items"] == []
    assert data["total"] == 0


# ---- save + read back ----
def test_save_and_today(plan_client):
    client, child, poem, char = plan_client
    resp = client.put(
        "/api/plan",
        params={"child_id": child["id"]},
        json={"category_ids": [poem["id"], char["id"]], "daily_count": 4},
    )
    assert resp.status_code == 200
    data = client.get("/api/plan/today", params={"child_id": child["id"]}).json()["data"]
    assert data["configured"] is True
    assert data["config"]["daily_count"] == 4
    assert set(data["config"]["category_ids"]) == {poem["id"], char["id"]}
    assert data["total"] == 4
    assert len(data["items"]) == 4
    assert all(item["done"] is False for item in data["items"])


def test_total_capped_by_candidate_pool(plan_client):
    client, child, poem, _ = plan_client
    # When only 1 unlearned item remains, total is capped at 1 even if daily_count=5.
    pool = client.get("/api/content/units", params={"category_id": poem["id"]}).json()["data"]
    client.put(
        "/api/plan",
        params={"child_id": child["id"]},
        json={"category_ids": [poem["id"]], "daily_count": 5},
    )
    # learn all but the last item yesterday → only 1 candidate left today
    for u in pool[:-1]:
        _learn(client, child["id"], poem["id"], u["id"], "2026-07-30")
    data = client.get("/api/plan/today", params={"child_id": child["id"]}).json()["data"]
    assert data["total"] == 1
    assert data["items"][0]["unit_id"] == pool[-1]["id"]


# ---- interleave order ----
def test_interleave_order(plan_client):
    client, child, poem, char = plan_client
    client.put(
        "/api/plan",
        params={"child_id": child["id"]},
        json={"category_ids": [poem["id"], char["id"]], "daily_count": 4},
    )
    data = client.get("/api/plan/today", params={"child_id": child["id"]}).json()["data"]
    cats = [item["category_id"] for item in data["items"]]
    # round-robin: poem, char, poem, char
    assert cats == [poem["id"], char["id"], poem["id"], char["id"]]


# ---- learned today stays in list, marked done ----
def test_learned_today_marks_done_stable(plan_client):
    client, child, poem, char = plan_client
    client.put(
        "/api/plan",
        params={"child_id": child["id"]},
        json={"category_ids": [poem["id"], char["id"]], "daily_count": 4},
    )
    data = client.get("/api/plan/today", params={"child_id": child["id"]}).json()["data"]
    first = data["items"][0]
    _learn(client, child["id"], first["category_id"], first["unit_id"], "2026-07-31")

    data2 = client.get("/api/plan/today", params={"child_id": child["id"]}).json()["data"]
    # still the same first item (stable within the day), now done
    assert data2["items"][0]["unit_id"] == first["unit_id"]
    assert data2["items"][0]["done"] is True
    assert data2["done_count"] == 1
    assert data2["total"] == 4


# ---- learned before today advances out ----
def test_learned_before_today_advances(plan_client):
    client, child, poem, _ = plan_client
    pool = client.get("/api/content/units", params={"category_id": poem["id"]}).json()["data"]
    client.put(
        "/api/plan",
        params={"child_id": child["id"]},
        json={"category_ids": [poem["id"]], "daily_count": 2},
    )
    before = client.get("/api/plan/today", params={"child_id": child["id"]}).json()["data"]
    first_two = [i["unit_id"] for i in before["items"]]

    # learn the first item YESTERDAY → it should drop out, next item fills in
    _learn(client, child["id"], poem["id"], first_two[0], "2026-07-30")
    after = client.get("/api/plan/today", params={"child_id": child["id"]}).json()["data"]
    after_ids = [i["unit_id"] for i in after["items"]]
    assert first_two[0] not in after_ids
    assert first_two[1] == after_ids[0]  # shifted up
    assert pool[2]["id"] == after_ids[1]  # third item now included


def test_all_learned_empty_plan(plan_client):
    client, child, poem, _ = plan_client
    pool = client.get("/api/content/units", params={"category_id": poem["id"]}).json()["data"]
    client.put(
        "/api/plan",
        params={"child_id": child["id"]},
        json={"category_ids": [poem["id"]], "daily_count": 3},
    )
    # learn the whole pool yesterday
    for u in pool:
        _learn(client, child["id"], poem["id"], u["id"], "2026-07-30")
    data = client.get("/api/plan/today", params={"child_id": child["id"]}).json()["data"]
    assert data["items"] == []
    assert data["total"] == 0


# ---- validation ----
def test_reject_empty_categories(plan_client):
    client, child, _, _ = plan_client
    resp = client.put(
        "/api/plan",
        params={"child_id": child["id"]},
        json={"category_ids": [], "daily_count": 3},
    )
    assert resp.status_code == 422


def test_reject_non_content_category(plan_client):
    client, child, _, _ = plan_client
    # a private/non-content category id — use a bogus large id
    resp = client.put(
        "/api/plan",
        params={"child_id": child["id"]},
        json={"category_ids": [999999], "daily_count": 3},
    )
    assert resp.status_code == 400


def test_reject_bad_daily_count(plan_client):
    client, child, poem, _ = plan_client
    resp = client.put(
        "/api/plan",
        params={"child_id": child["id"]},
        json={"category_ids": [poem["id"]], "daily_count": 0},
    )
    assert resp.status_code == 422


def test_other_parents_child_404(plan_client):
    client, child, poem, _ = plan_client
    # register a second parent, try to read the first child's plan
    resp = client.post(
        "/api/auth/register",
        json={"account": "parent2@test.com", "password": "secret123", "nickname": "妈妈"},
    ).json()
    token2 = resp["data"]["token"]
    client.headers.update({"Authorization": f"Bearer {token2}"})
    r = client.get("/api/plan/today", params={"child_id": child["id"]})
    assert r.status_code == 404


# ---- upsert idempotency ----
def test_put_upserts_not_duplicates(plan_client):
    client, child, poem, char = plan_client
    client.put(
        "/api/plan",
        params={"child_id": child["id"]},
        json={"category_ids": [poem["id"]], "daily_count": 2},
    )
    client.put(
        "/api/plan",
        params={"child_id": child["id"]},
        json={"category_ids": [char["id"]], "daily_count": 5},
    )
    data = client.get("/api/plan/today", params={"child_id": child["id"]}).json()["data"]
    assert data["config"]["daily_count"] == 5
    assert data["config"]["category_ids"] == [char["id"]]
