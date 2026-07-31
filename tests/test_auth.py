def test_register_and_login(client):
    r = client.post(
        "/api/auth/register",
        json={"account": "alice@test.com", "password": "pw123456", "nickname": "妈妈"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["code"] == 0
    assert body["data"]["token"]
    assert body["data"]["parent"]["account"] == "alice@test.com"

    r = client.post(
        "/api/auth/login", json={"account": "alice@test.com", "password": "pw123456"}
    )
    assert r.json()["code"] == 0
    assert r.json()["data"]["token"]


def test_duplicate_register_rejected(client):
    payload = {"account": "dup@test.com", "password": "pw123456"}
    client.post("/api/auth/register", json=payload)
    r = client.post("/api/auth/register", json=payload)
    assert r.status_code == 409
    assert r.json()["code"] == 409


def test_login_wrong_password(client):
    client.post("/api/auth/register", json={"account": "b@test.com", "password": "pw123456"})
    r = client.post("/api/auth/login", json={"account": "b@test.com", "password": "wrong"})
    assert r.status_code == 401


def test_me_requires_auth(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_token(auth_client):
    client, parent = auth_client
    r = client.get("/api/auth/me")
    assert r.json()["data"]["account"] == parent["account"]


def test_register_validation_error(client):
    r = client.post("/api/auth/register", json={"account": "x", "password": "123"})
    assert r.status_code == 422
    assert r.json()["code"] == 422
