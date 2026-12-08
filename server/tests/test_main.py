from fastapi.testclient import TestClient

from app.main import create_app
from app.core.config import get_settings


def test_create_app():
    app = create_app()

    assert app.title == get_settings().app_name
    assert app.version == "0.1.0"


def test_openapi_endpoint():
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert schema["info"]["title"] == get_settings().app_name
    assert "/api/v1/health" in schema["paths"] or any(
        path.endswith("/health") for path in schema["paths"]
    )


def test_docs_endpoint():
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/docs")

    assert response.status_code == 200


def test_redoc_endpoint():
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/redoc")

    assert response.status_code == 200
