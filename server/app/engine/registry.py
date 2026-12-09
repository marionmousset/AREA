from app.engine.node import Node

REQUIRED_ATTRIBUTES = ("type", "kind", "service", "description", "Params")


class NodeRegistry:
    """Node types known by the engine, filled once at startup."""

    def __init__(self) -> None:
        self._nodes: dict[str, type[Node]] = {}

    def register(self, node: type[Node]) -> None:
        missing = [attr for attr in REQUIRED_ATTRIBUTES if not hasattr(node, attr)]
        if missing:
            raise TypeError(f"[{node.__name__}] is missing {', '.join(missing)}")

        if node.type in self._nodes:
            raise ValueError(f"Node type [{node.type!r}] is registered twice.")

        self._nodes[node.type] = node

    def get(self, node_type: str) -> type[Node]:
        try:
            return self._nodes[node_type]
        except KeyError:
            raise KeyError(f"Unknown node type [{node_type!r}].") from None

    def all(self) -> list[type[Node]]:
        return list(self._nodes.values())
