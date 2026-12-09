from unittest.mock import MagicMock

from fastapi import APIRouter
from fastapi.testclient import TestClient

from app.api.v1 import health
from app.core.errors import AppError
from app.schemas.errors import error_responses

extra = APIRouter()


@extra.get("/_t/not-found", responses=error_responses(404))
async def not_found():
    raise AppError(404, "workflow_not_found", "Workflow 42 does not exist.")


@extra.get("/_t/validate")
async def validate(n: int):
    return {"n": n}


@extra.get("/_t/boom")
async def boom():
    raise RuntimeError("database password is hunter2")


def test_every_operation_documents_the_common_error_model(client):
    spec = client.get("/openapi.json").json()
    for path, methods in spec["paths"].items():
        for method, operation in methods.items():
            for status in ("422", "500"):
                schema = operation["responses"][status]["content"]["application/json"]["schema"]
                assert schema["$ref"].endswith("/ErrorResponse"), f"{method} {path} {status}"


def test_app_error_uses_the_common_shape(client):
    client.app.include_router(extra)
    r = client.get("/_t/not-found")
    assert r.status_code == 404
    assert r.json() == {"code": "workflow_not_found", "message": "Workflow 42 does not exist."}


def test_validation_error_has_details_and_does_not_echo_input(client):
    client.app.include_router(extra)
    r = client.get("/_t/validate", params={"n": "secret-value"})
    body = r.json()
    assert r.status_code == 422
    assert body["code"] == "validation_error"
    assert body["details"][0]["field"] == "query.n"
    assert "secret-value" not in r.text


def test_unknown_route_uses_the_common_shape(client):
    r = client.get("/does-not-exist")
    assert r.status_code == 404
    assert set(r.json()) == {"code", "message"}


def test_unhandled_exception_is_hidden_from_the_client(client):
    client.app.include_router(extra)
    safe = TestClient(client.app, raise_server_exceptions=False)
    r = safe.get("/_t/boom")
    assert r.status_code == 500
    assert r.json() == {"code": "internal_error", "message": "Unexpected server error."}
    assert "hunter2" not in r.text


def test_health_and_catalog(client, monkeypatch):
    monkeypatch.setattr(health, "engine", MagicMock())
    monkeypatch.setattr(health, "get_settings", lambda: MagicMock(smtp_host=None))
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "dependencies": {"database": "ok", "smtp": "not_configured"},
    }
    assert client.get("/api/v1/catalog").json() == []
