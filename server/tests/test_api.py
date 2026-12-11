from unittest.mock import MagicMock

from app.api.v1 import health

# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


def test_health(client, api_prefix, monkeypatch):
    monkeypatch.setattr(health, "engine", MagicMock())
    monkeypatch.setattr(health, "get_settings", lambda: MagicMock(smtp_host=None))
    response = client.get(f"{api_prefix}/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "dependencies": {"database": "ok", "smtp": "not_configured"},
    }


# ---------------------------------------------------------------------------
# Catalog
# ---------------------------------------------------------------------------


def test_get_catalog(client, api_prefix):
    response = client.get(f"{api_prefix}/catalog")

    assert response.status_code == 200
    assert response.json() == []


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------


def test_unknown_route(client, api_prefix):
    response = client.get(f"{api_prefix}/unknown")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"
