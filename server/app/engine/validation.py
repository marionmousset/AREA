"""Validation d'un workflow contre le registre des nodes, faite à la sauvegarde.

WorkflowDefinition vérifie la forme du JSON. Ici, on vérifie ce qui dépend des nodes existants :
- chaque type existe dans le registre ;
- le trigger est une ACTION, tous les autres nodes sont des REACTIONS ;
- les params de chaque node respectent son modèle Params.

Toutes les erreurs sont collectées, pas seulement la première,
pour que le client puisse toutes les afficher d'un coup.
"""

from pydantic import ValidationError

from app.engine.node import NodeKind
from app.engine.registry import NodeRegistry
from app.engine.workflow import NodeRef, WorkflowDefinition


class WorkflowValidationError(Exception):
    """Le workflow est invalide : `errors` liste chaque problème avec son emplacement."""

    def __init__(self, errors: list[dict, [str, str]]) -> None:
        super().__init__(f"{len(errors)} workflows validation error.s")
        # chaque erreur : {"field": "reactions.0.params.title", "message": "Field required"}
        self.errors = errors


def _check_node(
    ref: NodeRef,
    expected: NodeKind,
    loc: str,
    registry: NodeRegistry,
    errors: list[dict[str, str]],
) -> None:
    """Vérifie un node du workflow et ajoute ses erreurs à `errors`."""

    # le type doit exister : sinon inutile de vérifier le reste
    try:
        node = registry.get(ref.type)
    except KeyError:
        errors.append({"field": loc, "message": f"Unknown node type {ref.type!r}"})
        return

    # une action à la place d'une réaction (ou l'inverse) est refusée
    if node.kind is not expected:
        errors.append(
            {"field": loc, "message": f"{ref.type!r} is a {node.kind}, expected a {expected}"}
        )

    # les params sont validés par le modèle Params propre à ce node
    try:
        node.validate(ref.params)
    except ValidationError as exc:
        # une ValidationError peut contenir plusieurs erreurs : on les garde toutes
        for err in exc.errors():
            params = ".".join(str(part) for part in err["loc"])
            errors.append({"field": f"{loc}.params.{params}", "message": err["msg"]})


def validate_workflow(definition: WorkflowDefinition, registry: NodeRegistry) -> None:
    """Lève WorkflowValidationError si un node du workflow est invalide, ne renvoie rien sinon."""

    errors: list[dict[str, str]] = []

    _check_node(definition.trigger, NodeKind.ACTION, "trigger", registry, errors)

    # enumerate donne l'index de chaque réaction, pour indiquer laquelle pose problème
    for i, ref in enumerate(definition.reactions):
        _check_node(ref, NodeKind.REACTION, f"reactions.{i}", registry, errors)

    if definition.condition:
        # les deux branches ne contiennent que des réactions
        branches = {"then": definition.condition.then, "else": definition.condition.else_}
        for branch, refs in branches.items():
            _check_node(ref, NodeKind.REACTION, f"condition.{branch}.{i}", registry, errors)

    if errors:
        raise WorkflowValidationError(errors)
