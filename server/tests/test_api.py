# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


def test_health(client, api_prefix):
    response = client.get(f"{api_prefix}/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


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