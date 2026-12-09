import pytest
from pydantic import BaseModel

from app.engine.node import Node, NodeKind
from app.engine.nodes import ALL_NODES, build_registry
from app.engine.registry import NodeRegistry
from app.main import create_app


class FakeNode(Node):
    type = "fake.node"
    kind = NodeKind.REACTION
    service = "fake"
    description = "A node used by tests :)"

    class Params(BaseModel):
        text: str

    outputs = ("text",)

    async def execute(self, params, context):
        return {"text": params.text}


def test_registered_node_can_be_found_by_type():
    """A registered node is returned by its type."""

    registry = build_registry([FakeNode])
    assert registry.get("fake.node") is FakeNode
    assert registry.all() == [FakeNode]


def test_same_type_registered_twice_is_rejected():
    """Two nodes with the same type would silently overwrite each other."""

    with pytest.raises(ValueError):
        build_registry([FakeNode, FakeNode])


def test_incomplete_node_is_rejected():
    """A node missing required attributes fails at startup, not when a user runs it."""

    class Incomplete(Node):
        type = "fake.incomplete"

        async def execute(self, params, context):
            return {}

    with pytest.raises(TypeError, match="kind"):
        NodeRegistry().register(Incomplete)


def test_unknown_type_raise():
    """Asking for a type nobody registered raises a clear error."""

    with pytest.raises(KeyError):
        NodeRegistry().get("idk.you")


def test_all_real_nodes_are_valid():
    """Every node listed in ALL_NODES registers without errors."""

    assert len(build_registry(ALL_NODES).all()) == len(ALL_NODES)


def test_app_builds_registry_at_startup():
    """The app exposes the registry once created."""

    app = create_app()
    assert isinstance(app.state.registry, NodeRegistry)
