# -------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


def test_health(client, api_prefix):
    response = client.get(f"{api_prefix}/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_not_found(client, api_prefix):
    response = client.get(f"{api_prefix}/health/123")

    assert response.status_code == 404
    assert response.json()["code"] == "health_not_found"


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------


def test_auth_not_found(client, api_prefix):
    response = client.get(f"{api_prefix}/auth/123")

    assert response.status_code == 404
    assert response.json()["code"] == "auth_not_found"


# ---------------------------------------------------------------------------
# Catalog
# ---------------------------------------------------------------------------


def test_get_catalog(client, api_prefix):
    response = client.get(f"{api_prefix}/catalog")

    assert response.status_code == 200
    assert response.json() == []


def test_catalog_entry_not_found(client, api_prefix):
    response = client.get(f"{api_prefix}/catalog/123")

    assert response.status_code == 404
    assert response.json()["code"] == "catalog_not_found"


# ---------------------------------------------------------------------------
# Workflows
# ---------------------------------------------------------------------------


def test_workflow_not_found(client, api_prefix):
    response = client.get(f"{api_prefix}/workflows/123")

    assert response.status_code == 404
    assert response.json()["code"] == "workflow_not_found"


# ---------------------------------------------------------------------------
# Routing and validation
# ---------------------------------------------------------------------------


def test_unknown_route(client, api_prefix):
    response = client.get(f"{api_prefix}/unknown")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_invalid_catalog_id(client, api_prefix):
    response = client.get(f"{api_prefix}/catalog/not-an-integer")

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_invalid_workflow_id(client, api_prefix):
    response = client.get(f"{api_prefix}/workflows/invalid")

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
