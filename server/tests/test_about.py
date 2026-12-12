import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.api.about import build_about
from app.core.config import get_settings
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

    about = build_about(build_registry([FakeAction, FakeReaction]), get_settings())
    assert [s.id for s in about.services] == ["alpha", "zeta"]
    alpha, zeta = about.services
    assert [n.type for n in alpha.reactions] == ["alpha.reaction"]
    assert alpha.actions == []
    assert [n.type for n in zeta.actions] == ["zeta.action"]


def test_node_params_are_described_as_json_schema():
    """Clients get each node's params as JSON Schema and its published keys."""

    about = build_about(build_registry([FakeAction]), get_settings())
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
class NewAction(Node):
    """Node « ajouté plus tard » dans un service qui existe déjà (zeta)."""

    type = "zeta.new_action"
    kind = NodeKind.ACTION
    service = "zeta"
    description = "fake action"
    Params = FakeParams
    outputs = ("temperature",)

    async def execute(self, params, context):
        return {"temperature": 12}


class NewServiceNewReaction(Node):
    """Node « ajouté plus tard » d'un service qui n'existait pas encore (beta)."""

    type = "beta.new_reaction"
    kind = NodeKind.REACTION
    service = "beta"
    description = "fake reaction"
    Params = FakeParams

    async def execute(self, params, context):
        return {}


EXISTING = [FakeAction, FakeReaction]


def about_dict(nodes: list[type[Node]]) -> dict:
    """Le document /about.json construit pour ces nodes, en dict pour pouvoir le comparer."""

    return build_about(build_registry(nodes), get_settings()).model_dump()


def without_node(about: dict, node_type: str) -> dict:
    """Copie de `about` sans le node `node_type`, et sans son service s'il devient vide."""

    services = []
    for service in about["services"]:
        actions = [n for n in service["actions"] if n["type"] != node_type]
        reactions = [n for n in service["reactions"] if n["type"] != node_type]

        if actions or reactions:
            services.append({**service, "actions": actions, "reactions": reactions})

    return {**about, "services": services}


@pytest.mark.parametrize("new_node", [NewAction, NewServiceNewReaction])
def test_new_node_only_adds_itself_to_about(new_node):
    """ajouter un node à la liste suffit à le publier dans /about.json,
    sans toucher au reste du document ni à son format."""

    before = about_dict(EXISTING)
    after = about_dict([*EXISTING, new_node])

    # le format du document change pas
    assert after["schema_version"] == before["schema_version"]

    # tous les nodes du document « après », tous services confondus
    nodes = [n for s in after["services"] for n in s["actions"] + s["reactions"]]

    # le nouveau node apparaît, avec les mêmes champs que les autres
    added = next(n for n in nodes if n["type"] == new_node.type)
    assert added.keys() == nodes[0].keys()
    assert added["outputs"] == list(new_node.outputs)

    # sans lui, le document est exactement celui d'avant
    assert without_node(after, new_node.type) == before


class GmailAction(Node):
    """Node d'un service qui a un fournisseur OAuth dans la config (Google)."""

    type = "gmail.fake_action"
    kind = NodeKind.ACTION
    service = "gmail"
    description = "A fake Gmail action."
    Params = FakeParams

    async def execute(self, params, context):
        return {}


def test_services_say_if_they_use_oauth():
    """oauth vaut true pour un service connu de la config OAuth, false sinon."""

    about = build_about(build_registry([GmailAction, FakeAction]), get_settings())
    oauth = {service.id: service.oauth for service in about.services}
    assert oauth == {"gmail": True, "zeta": False}