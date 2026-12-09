import os

# Must run before `app.main` is imported: it builds the app, and so reads the settings, at import.
os.environ.setdefault("AREA_ENVIRONMENT", "test")
os.environ.setdefault("AREA_DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test")
os.environ.setdefault("AREA_SECRET_KEY", "test-secret")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())
