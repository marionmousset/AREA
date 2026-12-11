from abc import ABC, abstractmethod
from enum import StrEnum
from typing import Any, ClassVar

from pydantic import BaseModel


class NodeKind(StrEnum):
    ACTION = "action"
    REACTION = "reaction"


class Node(ABC):
    """Base class of every node type. A node is one step of a workflow.

    Attributes:
        type: Unique identifier of the node type, as "<service>.<name>"
            (e.g. "calendar.event_created").
            Stored in the workflow definition, so it must never change once released.
        kind: ACTION if the node triggers the workflow, REACTION if it acts on a service.
        service: Id of the service the node belongs to; must match a row of the `services` table.
        description: Short human-readable sentence shown to users in the catalog.
        Params: Pydantic model of the parameters the user configures for this node.
            Used to validate a workflow when it is saved and to generate the client form.
        outputs: Keys this node publishes for the next nodes, usable as {{ trigger.<key> }}.
            `execute` must return exactly these keys.
    """

    type: ClassVar[str]
    kind: ClassVar[NodeKind]
    service: ClassVar[str]
    description: ClassVar[str]
    Params: ClassVar[type[BaseModel]]
    outputs: ClassVar[tuple[str, ...]] = ()

    @classmethod
    def validate(cls, params: dict[str, Any]) -> BaseModel:
        return cls.Params.model_validate(params)

    @abstractmethod
    async def execute(self, params: BaseModel, context: dict[str, Any]) -> dict[str, Any]:
        """Run the node and return the published values, keyed by `outputs`."""
