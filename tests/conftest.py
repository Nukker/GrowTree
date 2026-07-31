import os

# Disable the background scheduler during tests: TestClient triggers the app
# lifespan, which would otherwise spawn a real scheduler thread ticking against
# the test DB. Reminder logic is tested directly via the service layer.
os.environ["GROWTREE_ENABLE_SCHEDULER"] = "0"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db

# Import all models so Base.metadata knows about every table.
import app.models.entities  # noqa: F401


@pytest.fixture
def engine():
    """A fresh in-memory SQLite engine per test (shared across connections)."""
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=eng)
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine):
    """A DB session bound to the per-test in-memory engine."""
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(engine):
    """TestClient with the app's DB dependency overridden to the test engine
    and preset data seeded."""
    from app.bootstrap import seed
    from app.main import app

    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    seed_session = TestingSession()
    seed(seed_session)
    seed_session.close()

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def auth_client(client):
    """A client already registered and carrying an Authorization header.

    Returns (client, parent_dict).
    """
    resp = client.post(
        "/api/auth/register",
        json={"account": "parent1@test.com", "password": "secret123", "nickname": "爸爸"},
    ).json()
    token = resp["data"]["token"]
    client.headers.update({"Authorization": f"Bearer {token}"})
    return client, resp["data"]["parent"]
