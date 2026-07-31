def _setup_child_and_category(client):
    subjects = {s["name"]: s["id"] for s in client.get("/api/subjects").json()["data"]}
    raz = next(
        c
        for c in client.get(f"/api/categories?subject_id={subjects['英语']}").json()["data"]
        if c["name"] == "RazABC"
    )
    child = client.post("/api/children", json={"name": "小明"}).json()["data"]
    return child["id"], raz["id"]


def test_enroll_list_unenroll(auth_client):
    client, _ = auth_client
    child_id, cat_id = _setup_child_and_category(client)

    assert client.get(f"/api/children/{child_id}/categories").json()["data"] == []

    client.post(f"/api/children/{child_id}/categories", json={"category_id": cat_id})
    enrolled = client.get(f"/api/children/{child_id}/categories").json()["data"]
    assert len(enrolled) == 1 and enrolled[0]["id"] == cat_id

    # idempotent
    client.post(f"/api/children/{child_id}/categories", json={"category_id": cat_id})
    assert len(client.get(f"/api/children/{child_id}/categories").json()["data"]) == 1

    client.delete(f"/api/children/{child_id}/categories/{cat_id}")
    assert client.get(f"/api/children/{child_id}/categories").json()["data"] == []


def test_cannot_enroll_into_others_child(client):
    a = client.post(
        "/api/auth/register", json={"account": "a@t.com", "password": "pw123456"}
    ).json()["data"]
    client.headers.update({"Authorization": f"Bearer {a['token']}"})
    child_id, cat_id = _setup_child_and_category(client)

    b = client.post(
        "/api/auth/register", json={"account": "b@t.com", "password": "pw123456"}
    ).json()["data"]
    client.headers.update({"Authorization": f"Bearer {b['token']}"})
    r = client.post(f"/api/children/{child_id}/categories", json={"category_id": cat_id})
    assert r.status_code == 404
