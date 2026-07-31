import pytest


@pytest.fixture
def ctx(auth_client):
    """Set up a child + a fresh self-built category (no preset units, so these
    tests fully control the unit set). Returns (client, ids)."""
    client, _ = auth_client
    subjects = {s["name"]: s["id"] for s in client.get("/api/subjects").json()["data"]}
    cat = client.post(
        "/api/categories", json={"subject_id": subjects["英语"], "name": "自建英语课"}
    ).json()["data"]
    child = client.post("/api/children", json={"name": "小明"}).json()["data"]
    client.post(f"/api/children/{child['id']}/categories", json={"category_id": cat["id"]})
    return client, {"child": child["id"], "cat": cat["id"], "english": subjects["英语"]}


def test_record_crud_and_timeline(ctx):
    client, ids = ctx
    r = client.post(
        "/api/records",
        json={
            "child_id": ids["child"],
            "category_id": ids["cat"],
            "learn_date": "2024-01-10",
            "duration_min": 20,
            "mastery": "good",
            "note": "读了Unit1",
        },
    )
    assert r.json()["code"] == 0
    rid = r.json()["data"]["id"]

    client.post(
        "/api/records",
        json={
            "child_id": ids["child"],
            "category_id": ids["cat"],
            "learn_date": "2024-01-12",
            "duration_min": 15,
            "mastery": "normal",
        },
    )

    listing = client.get(f"/api/records?child_id={ids['child']}").json()["data"]
    assert listing["total"] == 2
    # ordered by learn_date desc
    assert listing["items"][0]["learn_date"] == "2024-01-12"

    client.put(f"/api/records/{rid}", json={"duration_min": 30})
    assert client.delete(f"/api/records/{rid}").json()["code"] == 0
    assert client.get(f"/api/records?child_id={ids['child']}").json()["data"]["total"] == 1


def test_record_ownership_enforced(client):
    a = client.post(
        "/api/auth/register", json={"account": "a@t.com", "password": "pw123456"}
    ).json()["data"]
    client.headers.update({"Authorization": f"Bearer {a['token']}"})
    subjects = {s["name"]: s["id"] for s in client.get("/api/subjects").json()["data"]}
    raz = next(
        c
        for c in client.get(f"/api/categories?subject_id={subjects['英语']}").json()["data"]
        if c["name"] == "RazABC"
    )
    child = client.post("/api/children", json={"name": "A娃"}).json()["data"]
    rec = client.post(
        "/api/records",
        json={
            "child_id": child["id"],
            "category_id": raz["id"],
            "learn_date": "2024-01-10",
            "duration_min": 10,
        },
    ).json()["data"]

    b = client.post(
        "/api/auth/register", json={"account": "b@t.com", "password": "pw123456"}
    ).json()["data"]
    client.headers.update({"Authorization": f"Bearer {b['token']}"})
    assert client.get(f"/api/records?child_id={child['id']}").status_code == 404
    assert client.delete(f"/api/records/{rec['id']}").status_code == 404


def test_overview_flow_log_mode_no_units(ctx):
    """Category without units → completion_percent is null, minutes accumulate."""
    client, ids = ctx
    client.post(
        "/api/records",
        json={
            "child_id": ids["child"],
            "category_id": ids["cat"],
            "learn_date": "2024-01-10",
            "duration_min": 20,
        },
    )
    ov = client.get(f"/api/children/{ids['child']}/overview").json()["data"]
    assert len(ov) == 1
    cat = ov[0]["categories"][0]
    assert cat["completion_percent"] is None
    assert cat["total_minutes"] == 20
    assert cat["recent_learn_date"] == "2024-01-10"


def test_overview_completion_percent_with_units(ctx):
    client, ids = ctx
    # 4 units under the category
    unit_ids = []
    for i in range(4):
        u = client.post(
            "/api/units", json={"category_id": ids["cat"], "name": f"Unit {i}"}
        ).json()["data"]
        unit_ids.append(u["id"])

    # mark 1 done → 25%
    client.put(
        f"/api/children/{ids['child']}/progress",
        json={"unit_id": unit_ids[0], "status": "done"},
    )
    ov = client.get(f"/api/children/{ids['child']}/overview").json()["data"]
    cat = ov[0]["categories"][0]
    assert cat["unit_total"] == 4
    assert cat["unit_done"] == 1
    assert cat["completion_percent"] == 25.0
