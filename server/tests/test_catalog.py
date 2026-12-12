from pydantic import BaseModel

from app.api.v1.catalog import build_catalog
from app.core.config import get_settings
from app.engine.node import Node, NodeKind
from app.engine.nodes import build_registry


class FakeParams(BaseModel):
    city: str


class FakeAction(Node):
    type = "weather.city"
    kind = NodeKind.ACTION
    service = "weather"
    description = "A weather action."
    Params = FakeParams
    outputs = ("city",)

    async def execute(self, params, _context):
        del _context
        return {"city": params.city}


class FakeReaction(Node):
    type = "weather.notify"
    kind = NodeKind.REACTION
    service = "weather"
    description = "A weather reaction."
    Params = FakeParams

    async def execute(self, _params, _context):
        del _params, _context
        return {}


def test_catalog_is_built_from_registry():
    catalog = build_catalog(build_registry([FakeAction, FakeReaction]), get_settings())

    assert len(catalog) == 1
    service = catalog[0]
    assert service.id == "weather"
    assert service.name == "weather"
    assert service.requires_oauth is False
    assert service.actions[0].id == "weather.city"
    assert service.actions[0].outputs == ["city"]
    assert service.actions[0].params["required"] == ["city"]
    assert service.reactions[0].id == "weather.notify"


def test_catalog_endpoint_exposes_gmail_and_calendar(client):
    response = client.get("/api/v1/catalog")

    assert response.status_code == 200
    services = {service["id"]: service for service in response.json()}
    assert services["gmail"]["requires_oauth"] is True
    assert services["calendar"]["requires_oauth"] is True
    assert "gmail.newemail" in [action["id"] for action in services["gmail"]["actions"]]
    assert "calendar.create_event" in [
        reaction["id"] for reaction in services["calendar"]["reactions"]
    ]
