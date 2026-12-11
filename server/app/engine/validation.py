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
from app.engine.references import find_placeholders, parse_reference
from app.engine.registry import NodeRegistry
from app.engine.workflow import NodeRef, WorkflowDefinition

Available = dict[str, set[str]]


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


def _check_references(
    value: object,
    available: Available,
    loc: str,
    errors: list[dict[str, str]],
) -> None:
    """Vérifie chaque {{ node.key }} trouvé dans `value` contre le carnet `available`."""

    for placeholder in find_placeholders(value):
        # on reconstruit le texte tel que l'utilisateur l'a écrit pour le message d'erreur
        written = "{{" + placeholder + "}}"
        parsed = parse_reference(placeholder)

        if parsed is None:
            errors.append({"field": loc, "message": f"malformed reference {written}"})
            # on passe à la référence suivante, inutile de chercher ce node
            continue

        node, key = parsed

        if node not in available:
            errors.append({"field": loc, "message": f"{written}: no previous node named {node!r}"})
        elif key not in available[node]:
            errors.append(
                {"field": loc, "message": f"{written}: {node!r} does not publish {key!r}"}
            )


def _outputs(ref: NodeRef, registry: NodeRegistry) -> set[str]:
    """Clés publiées par le node, ou aucune si son type est inconnu.
    Un type inconnu est déjà signalé par _check_node
    """

    try:
        return set(registry.get(ref.type).outputs)
    except KeyError:
        return set()


def validate_workflow(definition: WorkflowDefinition, registry: NodeRegistry) -> None:
    """Lève WorkflowValidationError si un node ou une référence est invalide, ne renvoie rien sinon.
    Le workflow est parcouru dans l'ordre d'exécution : le carnet `available` grandit
    au fur et à mesure, chaque node ne peut donc citer que ceux exécutés avant lui.
    """

    errors: list[dict[str, str]] = []

    # le trigger s'exécute en premier : carnet vide, il ne peut citer aucun node
    _check_node(definition.trigger, NodeKind.ACTION, "trigger", registry, errors)
    _check_references(definition.trigger.params, {}, "trigger.params", errors)
    available: Available = {"trigger": _outputs(definition.trigger, registry)}

    # réactions communes, dans l'ordre : chacune voit le trigger et les réactions avant elle
    for i, ref in enumerate(definition.reactions):
        _check_node(ref, NodeKind.REACTION, f"reactions.{i}", registry, errors)
        _check_references(ref.params, available, f"reactions.{i}.params", errors)
        # une réaction sans id ne peut pas être citée : on ne l'ajoute pas au carnet
        if ref.id:
            available[ref.id] = _outputs(ref, registry)

    if definition.condition:
        condition = definition.condition
        # le test voit tout ce qui précède la condition
        _check_references(condition.left, available, "condition.left", errors)
        _check_references(condition.right, available, "condition.right", errors)

        branches = {"then": condition.then, "else": condition.else_}
        for branch, refs in branches.items():
            # chaque branche part d'une copie du carnet : ce que publie then
            # n'existe pas dans else, puisqu'une seule des deux s'exécute
            branch_available = dict(available)
            for i, ref in enumerate(refs):
                loc = f"condition.{branch}.{i}"
                _check_node(ref, NodeKind.REACTION, loc, registry, errors)
                _check_references(ref.params, branch_available, f"{loc}.params", errors)
                if ref.id:
                    branch_available[ref.id] = _outputs(ref, registry)

    if errors:
        raise WorkflowValidationError(errors)
