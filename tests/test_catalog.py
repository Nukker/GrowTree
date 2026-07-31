def test_list_subjects(auth_client):
    client, _ = auth_client
    subjects = client.get("/api/subjects").json()["data"]
    assert {s["name"] for s in subjects} == {"语文", "数学", "英语", "科学"}


def test_list_preset_categories_by_subject(auth_client):
    client, _ = auth_client
    subjects = {s["name"]: s["id"] for s in client.get("/api/subjects").json()["data"]}
    english_id = subjects["英语"]
    cats = client.get(f"/api/categories?subject_id={english_id}").json()["data"]
    names = {c["name"] for c in cats}
    assert "RazABC" in names and "Lingumi" in names
    assert all(c["scope"] == "public" for c in cats)


def test_create_private_category_and_visibility(client):
    # parent A creates a private category
    a = client.post(
        "/api/auth/register", json={"account": "a@t.com", "password": "pw123456"}
    ).json()["data"]
    client.headers.update({"Authorization": f"Bearer {a['token']}"})
    subjects = {s["name"]: s["id"] for s in client.get("/api/subjects").json()["data"]}
    r = client.post(
        "/api/categories", json={"subject_id": subjects["数学"], "name": "自建口算"}
    ).json()["data"]
    assert r["scope"] == "private" and r["owner_id"] == a["parent"]["id"]

    a_sees = {c["name"] for c in client.get("/api/categories").json()["data"]}
    assert "自建口算" in a_sees

    # parent B must not see A's private category
    b = client.post(
        "/api/auth/register", json={"account": "b@t.com", "password": "pw123456"}
    ).json()["data"]
    client.headers.update({"Authorization": f"Bearer {b['token']}"})
    b_sees = {c["name"] for c in client.get("/api/categories").json()["data"]}
    assert "自建口算" not in b_sees
    assert "RazABC" in b_sees  # public still visible


def test_unit_multilevel_tree(auth_client):
    client, _ = auth_client
    subjects = {s["name"]: s["id"] for s in client.get("/api/subjects").json()["data"]}
    # Use a fresh self-built category so the tree is fully under test control
    # (preset categories like RazABC now ship with seeded units).
    cat = client.post(
        "/api/categories", json={"subject_id": subjects["英语"], "name": "自建树测试"}
    ).json()["data"]
    level1 = client.post(
        "/api/units", json={"category_id": cat["id"], "name": "Level 1"}
    ).json()["data"]
    client.post(
        "/api/units",
        json={"category_id": cat["id"], "name": "Unit 1", "parent_unit_id": level1["id"]},
    )
    client.post(
        "/api/units",
        json={"category_id": cat["id"], "name": "Unit 2", "parent_unit_id": level1["id"]},
    )

    tree = client.get(f"/api/units?category_id={cat['id']}").json()["data"]
    assert len(tree) == 1
    assert tree[0]["name"] == "Level 1"
    assert {u["name"] for u in tree[0]["children"]} == {"Unit 1", "Unit 2"}


def test_preset_category_ships_with_units(auth_client):
    """Preset categories with a known structure expose seeded public units."""
    client, _ = auth_client
    subjects = {s["name"]: s["id"] for s in client.get("/api/subjects").json()["data"]}
    raz = next(
        c
        for c in client.get(f"/api/categories?subject_id={subjects['英语']}").json()["data"]
        if c["name"] == "RazABC"
    )
    tree = client.get(f"/api/units?category_id={raz['id']}").json()["data"]
    assert len(tree) == 29  # aa, A-Z, Z1, Z2
    assert tree[0]["name"] == "aa 级"
