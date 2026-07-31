import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Base, SessionLocal, engine
from app.models.entities import Category, ContentDetail, Subject, Unit
from app.models.enums import Scope
from app.seed_content import CONTENT_SEED
from app.seed_data import PRESET_CATEGORIES, PRESET_UNITS, SUBJECTS


def create_tables() -> None:
    """Create all tables if they don't exist."""
    Base.metadata.create_all(bind=engine)


def seed(db: Session) -> None:
    """Idempotently insert preset subjects and public categories.

    Safe to call on every startup: existing rows (matched by name) are skipped.
    """
    # Subjects
    existing_subjects = {s.name: s for s in db.scalars(select(Subject)).all()}
    for idx, name in enumerate(SUBJECTS):
        if name not in existing_subjects:
            subject = Subject(name=name, sort=idx)
            db.add(subject)
            existing_subjects[name] = subject
    db.flush()

    # Preset public categories under each subject
    for subject_name, category_names in PRESET_CATEGORIES.items():
        subject = existing_subjects[subject_name]
        existing_cat_names = {
            c.name
            for c in db.scalars(
                select(Category).where(
                    Category.subject_id == subject.id, Category.scope == Scope.public
                )
            ).all()
        }
        for idx, cat_name in enumerate(category_names):
            if cat_name not in existing_cat_names:
                db.add(
                    Category(
                        subject_id=subject.id,
                        name=cat_name,
                        scope=Scope.public,
                        owner_id=None,
                        sort=idx,
                    )
                )
    db.flush()

    seed_units(db)
    seed_content(db)
    db.commit()


def _insert_unit_nodes(db, category_id, nodes, parent_unit_id=None):
    """Recursively insert a preset unit subtree as public units.

    Each node is a leaf name (str) or {"name", "children": [...]}. Idempotent:
    a node is skipped if a public unit with the same (category, parent, name)
    already exists, so existing children are still walked and back-filled.
    """
    for idx, node in enumerate(nodes):
        if isinstance(node, dict):
            name, children = node["name"], node.get("children", [])
        else:
            name, children = node, []

        unit = db.scalar(
            select(Unit).where(
                Unit.category_id == category_id,
                Unit.parent_unit_id.is_(parent_unit_id),
                Unit.name == name,
                Unit.scope == Scope.public,
            )
        )
        if unit is None:
            unit = Unit(
                category_id=category_id,
                parent_unit_id=parent_unit_id,
                name=name,
                sort=idx,
                scope=Scope.public,
                owner_id=None,
            )
            db.add(unit)
            db.flush()  # assign id so children can reference it
        if children:
            _insert_unit_nodes(db, category_id, children, parent_unit_id=unit.id)


def seed_units(db: Session) -> None:
    """Idempotently insert preset public unit trees for known categories.

    Units are attached to the public preset category of the matching name.
    Safe to call on every startup.
    """
    for cat_name, nodes in PRESET_UNITS.items():
        category = db.scalar(
            select(Category).where(
                Category.name == cat_name, Category.scope == Scope.public
            )
        )
        if category is None:
            continue
        _insert_unit_nodes(db, category.id, nodes)


def seed_content(db: Session) -> None:
    """Idempotently seed the curated content library (内容库).

    For each grouping in CONTENT_SEED: ensure the public category exists (create
    it under the mapped subject if missing), then for each item ensure a public
    unit (keyed by name) and its 1:1 ContentDetail exist. Safe on every startup —
    existing units/details are skipped; user records and private data untouched.
    """
    subjects = {s.name: s for s in db.scalars(select(Subject)).all()}

    for cat_name, group in CONTENT_SEED.items():
        subject = subjects.get(group["subject"])
        if subject is None:  # subjects are seeded above; guard defensively
            continue

        category = db.scalar(
            select(Category).where(
                Category.name == cat_name, Category.scope == Scope.public
            )
        )
        if category is None:
            # Sort after any existing public categories in this subject.
            existing = db.scalars(
                select(Category).where(
                    Category.subject_id == subject.id, Category.scope == Scope.public
                )
            ).all()
            category = Category(
                subject_id=subject.id,
                name=cat_name,
                scope=Scope.public,
                owner_id=None,
                sort=len(existing),
            )
            db.add(category)
            db.flush()

        content_type = group["content_type"]
        for idx, item in enumerate(group["items"]):
            unit = db.scalar(
                select(Unit).where(
                    Unit.category_id == category.id,
                    Unit.parent_unit_id.is_(None),
                    Unit.name == item["name"],
                    Unit.scope == Scope.public,
                )
            )
            if unit is None:
                unit = Unit(
                    category_id=category.id,
                    parent_unit_id=None,
                    name=item["name"],
                    sort=idx,
                    scope=Scope.public,
                    owner_id=None,
                )
                db.add(unit)
                db.flush()

            detail = db.scalar(
                select(ContentDetail).where(ContentDetail.unit_id == unit.id)
            )
            if detail is None:
                db.add(
                    ContentDetail(
                        unit_id=unit.id,
                        content_type=content_type,
                        body=json.dumps(item["body"], ensure_ascii=False),
                    )
                )
    db.flush()


def init_db() -> None:
    """Create tables and seed preset data. Called at app startup."""
    create_tables()
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()
