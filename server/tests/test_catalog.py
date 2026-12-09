def test_catalog_starts_empty(client):
    assert client.get("/api/v1/catalog").json() == []
