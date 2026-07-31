from sqlalchemy import select

from app.bootstrap import seed_content
from app.models.entities import Category, ContentDetail, Unit
from app.models.enums import ContentType, Scope
from app.seed_content import CONTENT_SEED


# ---- seed idempotency & structure (service/db layer) ----
def _seed_twice(db):
    # `db` fixture starts empty; seed_content needs subjects + categories to exist.
    from app.bootstrap import seed

    seed(db)  # first full seed (subjects, categories, units, content)
    seed_content(db)  # explicit second content pass
    db.commit()


def test_seed_content_is_idempotent(db):
    _seed_twice(db)
    first = db.scalar(select(ContentDetail).where(ContentDetail.unit_id.isnot(None)))
    assert first is not None
    count1 = len(db.scalars(select(ContentDetail)).all())
    # seed again — no duplicates
    seed_content(db)
    db.commit()
    count2 = len(db.scalars(select(ContentDetail)).all())
    assert count1 == count2


def test_seed_content_fills_existing_categories(db):
    _seed_twice(db)
    # 古诗 / 生字 already exist as preset public categories; they get units + details
    for cat_name in ("古诗", "生字"):
        cat = db.scalar(
            select(Category).where(
                Category.name == cat_name, Category.scope == Scope.public
            )
        )
        assert cat is not None
        units = db.scalars(
            select(Unit).where(Unit.category_id == cat.id, Unit.scope == Scope.public)
        ).all()
        assert len(units) == len(CONTENT_SEED[cat_name]["items"])
        # every unit has a 1:1 detail
        for u in units:
            detail = db.scalar(
                select(ContentDetail).where(ContentDetail.unit_id == u.id)
            )
            assert detail is not None


def test_seeded_units_are_public(db):
    _seed_twice(db)
    poem_cat = db.scalar(
        select(Category).where(Category.name == "古诗", Category.scope == Scope.public)
    )
    units = db.scalars(select(Unit).where(Unit.category_id == poem_cat.id)).all()
    assert units
    for u in units:
        assert u.scope == Scope.public
        assert u.owner_id is None


# ---- API: categories ----
def test_content_categories_requires_auth(client):
    # no Authorization header → 401
    assert client.get("/api/content/categories").status_code == 401


def test_content_categories_lists_seeded(auth_client):
    client, _ = auth_client
    cats = client.get("/api/content/categories").json()["data"]
    names = {c["name"] for c in cats}
    assert "古诗" in names and "生字" in names
    poem = next(c for c in cats if c["name"] == "古诗")
    assert poem["content_type"] == "poem"
    assert poem["item_count"] == len(CONTENT_SEED["古诗"]["items"])
    assert poem["subject_name"] == "语文"


# ---- API: units ----
def test_content_units_lists_items(auth_client):
    client, _ = auth_client
    cats = client.get("/api/content/categories").json()["data"]
    poem_cat = next(c for c in cats if c["name"] == "古诗")
    units = client.get(
        "/api/content/units", params={"category_id": poem_cat["id"]}
    ).json()["data"]
    assert len(units) == len(CONTENT_SEED["古诗"]["items"])
    names = {u["name"] for u in units}
    assert "静夜思" in names
    assert all(u["content_type"] == "poem" for u in units)


# ---- API: detail ----
def test_content_detail_deserializes_body(auth_client):
    client, _ = auth_client
    cats = client.get("/api/content/categories").json()["data"]
    poem_cat = next(c for c in cats if c["name"] == "古诗")
    units = client.get(
        "/api/content/units", params={"category_id": poem_cat["id"]}
    ).json()["data"]
    jing = next(u for u in units if u["name"] == "静夜思")
    detail = client.get("/api/content/detail", params={"unit_id": jing["id"]}).json()[
        "data"
    ]
    assert detail["content_type"] == "poem"
    assert detail["body"]["author"] == "李白"
    assert "床前明月光" in detail["body"]["content"]


def test_content_detail_character_body(auth_client):
    client, _ = auth_client
    cats = client.get("/api/content/categories").json()["data"]
    char_cat = next(c for c in cats if c["name"] == "生字")
    units = client.get(
        "/api/content/units", params={"category_id": char_cat["id"]}
    ).json()["data"]
    ri = next(u for u in units if u["name"] == "日")
    detail = client.get("/api/content/detail", params={"unit_id": ri["id"]}).json()[
        "data"
    ]
    assert detail["content_type"] == "character"
    assert detail["body"]["pinyin"] == "rì"
    assert isinstance(detail["body"]["words"], list)


def test_content_detail_404_for_unknown_unit(auth_client):
    client, _ = auth_client
    resp = client.get("/api/content/detail", params={"unit_id": 999999})
    assert resp.status_code == 404


# ---- "学过了" flow: viewing content generates a record ----
def test_learned_generates_record_on_content_unit(auth_client):
    client, _ = auth_client
    # add a child
    child = client.post("/api/children", json={"name": "小明"}).json()["data"]

    cats = client.get("/api/content/categories").json()["data"]
    poem_cat = next(c for c in cats if c["name"] == "古诗")
    units = client.get(
        "/api/content/units", params={"category_id": poem_cat["id"]}
    ).json()["data"]
    jing = next(u for u in units if u["name"] == "静夜思")

    # "学过了" = POST /api/records with the content category + unit
    rec = client.post(
        "/api/records",
        json={
            "child_id": child["id"],
            "category_id": poem_cat["id"],
            "unit_id": jing["id"],
            "learn_date": "2026-07-31",
            "duration_min": 10,
            "mastery": "normal",
        },
    ).json()["data"]
    assert rec["unit_id"] == jing["id"]
    assert rec["duration_min"] == 10

    # each view generates a NEW record (repeat allowed)
    rec2 = client.post(
        "/api/records",
        json={
            "child_id": child["id"],
            "category_id": poem_cat["id"],
            "unit_id": jing["id"],
            "learn_date": "2026-07-31",
            "duration_min": 15,
            "mastery": "good",
        },
    ).json()["data"]
    assert rec2["id"] != rec["id"]

    # both show up in the child's records
    listing = client.get("/api/records", params={"child_id": child["id"]}).json()["data"]
    assert listing["total"] == 2


def test_content_unit_not_editable_by_parent(auth_client):
    client, _ = auth_client
    cats = client.get("/api/content/categories").json()["data"]
    poem_cat = next(c for c in cats if c["name"] == "古诗")
    units = client.get(
        "/api/content/units", params={"category_id": poem_cat["id"]}
    ).json()["data"]
    jing = next(u for u in units if u["name"] == "静夜思")
    # public unit owned by platform → parent cannot rename it
    resp = client.put(f"/api/units/{jing['id']}", json={"name": "改名"})
    assert resp.status_code in (403, 404)
