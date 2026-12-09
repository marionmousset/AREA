import os

# Must run before `app.main` is imported: it builds the app, and so reads the settings, at import.
os.environ.setdefault("AREA_ENVIRONMENT", "test")
os.environ.setdefault("AREA_DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test")
os.environ.setdefault("AREA_SECRET_KEY", "test-secret")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


@pytest.fixture
def api_prefix() -> str:
    """URL prefix of the versioned API, e.g. "/api/v1". Same value the app mounts its routes on."""
    return get_settings().api_v1_prefix