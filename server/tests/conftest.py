import os

# Must run before `app.main` is imported: it builds the app, and so reads the settings, at import.
os.environ.setdefault("AREA_ENVIRONMENT", "test")
os.environ.setdefault("AREA_DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test")
os.environ.setdefault("AREA_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Base  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


@pytest.fixture
def api_prefix() -> str:
    """URL prefix of the versioned API, e.g. "/api/v1"."""
    return get_settings().api_v1_prefix


@pytest.fixture(scope="session")
def db_engine():
    """A real, throwaway PostgreSQL (the models use JSONB). Never the product database."""
    url = os.environ.get("AREA_TEST_DATABASE_URL")
    if not url:
        if os.environ.get("CI"):
            pytest.fail("AREA_TEST_DATABASE_URL must be set in CI")
        pytest.skip("AREA_TEST_DATABASE_URL not set: database tests skipped")

    engine = create_engine(url)
    try:
        engine.connect().close()
    except OperationalError:
        if os.environ.get("CI"):
            raise
        pytest.skip("test database unreachable: database tests skipped")

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(db_engine):
    """A session whose changes are rolled back after each test, even if the test commits."""
    connection = db_engine.connect()
    outer = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer.rollback()
        connection.close()
