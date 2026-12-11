from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.api.about import build_about
from app.engine.node import Node, NodeKind
from app.engine.nodes import build_registry
from app.main import create_app
from app.schemas.about import ABOUT_SCHEMA_VERSION


class FakeParams(BaseModel):
    city: str


class FakeAction(Node):
    type = "zeta.action"
    kind = NodeKind.ACTION
    service = "zeta"
    description = "A fake action."
    Params = FakeParams
    outputs = ("city",)

    async def execute(self, params, context):
        return {"city": params.city}


class FakeReaction(Node):
    type = "alpha.reaction"
    kind = NodeKind.REACTION
    service = "alpha"
    description = "A fake reaction."
    Params = FakeParams

    async def execute(self, params, context):
        return {}


def test_nodes_are_grouped_by_service_and_kind():
    """Actions and reactions land in their service, services sorted by id."""

    about = build_about(build_registry([FakeAction, FakeReaction]))
    assert [s.id for s in about.services] == ["alpha", "zeta"]
    alpha, zeta = about.services
    assert [n.type for n in alpha.reactions] == ["alpha.reaction"]
    assert alpha.actions == []
    assert [n.type for n in zeta.actions] == ["zeta.action"]


def test_node_params_are_described_as_json_schema():
    """Clients get each node's params as JSON Schema and its published keys."""

    about = build_about(build_registry([FakeAction]))
    action = about.services[0].actions[0]
    assert action.params["required"] == ["city"]
    assert action.params["properties"]["city"]["type"] == "string"
    assert action.outputs == ["city"]


def test_about_json_endpoint_serves_the_registry():
    """GET /about.json returns the document built from the app's registry."""

    app = create_app()
    app.state.registry = build_registry([FakeAction])
    response = TestClient(app).get("/about.json")
    assert response.status_code == 200
    body = response.json()
    assert body["schema_version"] == ABOUT_SCHEMA_VERSION
    assert body["services"][0]["actions"][0]["type"] == "zeta.action"


def test_gmail_new_email_action_is_in_the_catalog():
    app = create_app()

    response = TestClient(app).get("/about.json")

    assert response.status_code == 200
    gmail = next(service for service in response.json()["services"] if service["id"] == "gmail")
    action = next(node for node in gmail["actions"] if node["type"] == "gmail.newemail")
    assert action["outputs"] == ["id", "thread_id", "sender", "subject", "body"]
    assert action["params"]["properties"]["query"]["default"] == "in:inbox"


def test_gmail_send_email_reaction_is_in_the_catalog():
    app = create_app()

    response = TestClient(app).get("/about.json")

    assert response.status_code == 200
    gmail = next(service for service in response.json()["services"] if service["id"] == "gmail")
    reaction = next(node for node in gmail["reactions"] if node["type"] == "gmail.send_email")
    assert reaction["outputs"] == ["message_id"]
    assert set(reaction["params"]["properties"]) == {"to", "subject", "body"}


def test_calendar_event_created_action_is_in_the_catalog():
    app = create_app()

    response = TestClient(app).get("/about.json")

    assert response.status_code == 200
    calendar = next(
        service for service in response.json()["services"] if service["id"] == "calendar"
    )
    action = next(
        node for node in calendar["actions"] if node["type"] == "calendar.event_created"
    )
    assert action["outputs"] == [
        "id",
        "summary",
        "description",
        "location",
        "html_link",
        "start",
        "end",
        "created",
        "updated",
    ]
    assert action["params"]["properties"]["calendar_id"]["default"] == "primary"


def test_calendar_create_event_reaction_is_in_the_catalog():
    app = create_app()

    response = TestClient(app).get("/about.json")

    assert response.status_code == 200
    calendar = next(
        service for service in response.json()["services"] if service["id"] == "calendar"
    )
    reaction = next(
        node for node in calendar["reactions"] if node["type"] == "calendar.create_event"
    )
    assert reaction["outputs"] == ["event_id", "html_link"]
    assert set(reaction["params"]["properties"]) == {
        "calendar_id",
        "summary",
        "start",
        "end",
        "description",
        "location",
    }
