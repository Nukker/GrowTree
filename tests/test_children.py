def test_child_crud(auth_client):
    client, _ = auth_client

    # create
    r = client.post("/api/children", json={"name": "小明", "birthday": "2020-05-01"})
    assert r.json()["code"] == 0
    child = r.json()["data"]
    assert child["name"] == "小明"
    cid = child["id"]

    # list
    r = client.get("/api/children")
    assert len(r.json()["data"]) == 1

    # update
    r = client.put(f"/api/children/{cid}", json={"name": "小明明"})
    assert r.json()["data"]["name"] == "小明明"

    # delete
    assert client.delete(f"/api/children/{cid}").json()["code"] == 0
    assert len(client.get("/api/children").json()["data"]) == 0


def test_children_isolated_between_parents(client):
    # parent A creates a child
    a = client.post(
        "/api/auth/register", json={"account": "a@test.com", "password": "pw123456"}
    ).json()["data"]
    client.headers.update({"Authorization": f"Bearer {a['token']}"})
    cid = client.post("/api/children", json={"name": "A娃"}).json()["data"]["id"]

    # parent B logs in, must not see or touch A's child
    b = client.post(
        "/api/auth/register", json={"account": "b@test.com", "password": "pw123456"}
    ).json()["data"]
    client.headers.update({"Authorization": f"Bearer {b['token']}"})

    assert client.get("/api/children").json()["data"] == []
    assert client.put(f"/api/children/{cid}", json={"name": "hack"}).status_code == 404
    assert client.delete(f"/api/children/{cid}").status_code == 404


def test_children_require_auth(client):
    assert client.get("/api/children").status_code == 401
