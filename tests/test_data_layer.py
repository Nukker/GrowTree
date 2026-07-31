from datetime import date

from sqlalchemy import select

from app.bootstrap import seed
from app.models.entities import (
    Category,
    Child,
    ChildUnitProgress,
    Parent,
    Record,
    Subject,
    Unit,
)
from app.models.enums import Mastery, ProgressStatus, Scope
from app.seed_content import CONTENT_SEED
from app.seed_data import PRESET_CATEGORIES, PRESET_UNITS, SUBJECTS


def _count_content_units():
    """Total content-library units seeded (one per curated item)."""
    return sum(len(g["items"]) for g in CONTENT_SEED.values())


def _expected_category_count():
    """Preset categories + content-library categories that presets don't cover
    (seed_content creates any missing public category, e.g. 英语单词/数字游戏/百科知识)."""
    preset_names = {name for names in PRESET_CATEGORIES.values() for name in names}
    extra = [name for name in CONTENT_SEED if name not in preset_names]
    return sum(len(v) for v in PRESET_CATEGORIES.values()) + len(extra)


def test_seed_inserts_subjects_and_categories(db):
    seed(db)

    subjects = db.scalars(select(Subject)).all()
    assert {s.name for s in subjects} == set(SUBJECTS)

    categories = db.scalars(select(Category)).all()
    assert len(categories) == _expected_category_count()
    assert all(c.scope == Scope.public and c.owner_id is None for c in categories)


def _count_preset_units(nodes):
    """Total nodes in a preset unit tree (leaves + inner nodes)."""
    total = 0
    for node in nodes:
        total += 1
        if isinstance(node, dict):
            total += _count_preset_units(node.get("children", []))
    return total


def test_seed_is_idempotent(db):
    seed(db)
    seed(db)  # second run must not duplicate

    subjects = db.scalars(select(Subject)).all()
    assert len(subjects) == len(SUBJECTS)

    categories = db.scalars(select(Category)).all()
    assert len(categories) == _expected_category_count()

    # Neither preset units nor content-library units duplicate across reseeds.
    expected_units = (
        sum(_count_preset_units(v) for v in PRESET_UNITS.values())
        + _count_content_units()
    )
    units = db.scalars(select(Unit)).all()
    assert len(units) == expected_units


def test_seed_inserts_preset_units(db):
    seed(db)

    # All preset units are public platform units.
    units = db.scalars(select(Unit)).all()
    assert units, "expected preset units to be seeded"
    assert all(u.scope == Scope.public and u.owner_id is None for u in units)

    # RazABC gets the full 29-level flat sequence.
    raz = db.scalar(
        select(Category).where(Category.name == "RazABC", Category.scope == Scope.public)
    )
    raz_units = db.scalars(select(Unit).where(Unit.category_id == raz.id)).all()
    assert len(raz_units) == 29
    assert all(u.parent_unit_id is None for u in raz_units)

    # 莫比爱数学 gets a two-level tree: 3 stages x (stage + 2 volumes).
    mobi = db.scalar(
        select(Category).where(
            Category.name == "莫比爱数学", Category.scope == Scope.public
        )
    )
    mobi_units = db.scalars(select(Unit).where(Unit.category_id == mobi.id)).all()
    stages = [u for u in mobi_units if u.parent_unit_id is None]
    volumes = [u for u in mobi_units if u.parent_unit_id is not None]
    assert len(stages) == 3
    assert len(volumes) == 6
    assert all(v.parent_unit_id in {s.id for s in stages} for v in volumes)


def test_relationships_and_cascade(db):
    seed(db)
    parent = Parent(account="p@test.com", password_hash="x", nickname="爸爸")
    db.add(parent)
    db.flush()

    child = Child(parent_id=parent.id, name="小明", birthday=date(2020, 5, 1))
    db.add(child)
    db.flush()

    english = db.scalar(select(Subject).where(Subject.name == "英语"))
    raz = db.scalar(select(Category).where(Category.name == "RazABC"))
    unit = Unit(category_id=raz.id, name="Level 1", scope=Scope.public)
    db.add(unit)
    db.flush()

    rec = Record(
        child_id=child.id,
        category_id=raz.id,
        unit_id=unit.id,
        learn_date=date(2024, 1, 1),
        duration_min=20,
        mastery=Mastery.good,
        note="读完了",
    )
    prog = ChildUnitProgress(child_id=child.id, unit_id=unit.id, status=ProgressStatus.done)
    db.add_all([rec, prog])
    db.commit()

    assert raz.subject_id == english.id
    assert child.records[0].duration_min == 20
    assert parent.children[0].name == "小明"


def test_user_category_is_private_with_owner(db):
    seed(db)
    parent = Parent(account="u@test.com", password_hash="x")
    db.add(parent)
    db.flush()
    math = db.scalar(select(Subject).where(Subject.name == "数学"))

    custom = Category(subject_id=math.id, name="自建口算", scope=Scope.private, owner_id=parent.id)
    db.add(custom)
    db.commit()

    assert custom.scope == Scope.private
    assert custom.owner_id == parent.id
