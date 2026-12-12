from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, ClassVar

from pydantic import BaseModel


class NodeKind(StrEnum):
    ACTION = "action"
    REACTION = "reaction"


# ça fait que c'est non modifiable
@dataclass(frozen=True)
class ExecutionContext:
    """Ce que l'exécuteur fournit à un node quand il l'exécute, en plus de ses params."""

    # token OAuth de l'utilisateur pour le service du node, déjà valide
    # factice pour un service sans OAuth (ex : météo) et le node l'ignore + ne l'envoie jamais
    access_token: str


@dataclass(frozen=True)
class TriggerEvent:
    """Un événement détecté par une action : ce qui déclenche un run du workflow."""

    # identifiant unique de l'événement chez le service
    # enregistré dans hook_events pour ne jamais lancer deux runs pour le même événement
    id: str
    # valeurs publiées pour les nodes suivants, clés = `outputs` de l'action
    outputs: dict[str, Any]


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
            Returned by `execute` (reaction) or in each event's `outputs` (action).
    """

    type: ClassVar[str]
    kind: ClassVar[NodeKind]
    service: ClassVar[str]
    description: ClassVar[str]
    Params: ClassVar[type[BaseModel]]
    outputs: ClassVar[tuple[str, ...]] = ()
    initial_poll_marks_seen: ClassVar[bool] = False

    @classmethod
    def validate(cls, params: dict[str, Any]) -> BaseModel:
        return cls.Params.model_validate(params)

    @abstractmethod
    async def execute(
        self, params: BaseModel, context: ExecutionContext
    ) -> dict[str, Any] | list[TriggerEvent]:
        """Run the node.
        - Reaction: do the action and return its published values, keyed by `outputs`.
        - Action: return the events detected since the last poll, [] if nothing new (NOT NONE).
            Each event's `outputs` is keyed by `outputs`.
        """
