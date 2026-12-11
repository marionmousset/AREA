"""Exécuteur : fait tourner un workflow une fois son trigger détecté.
Ordre : réactions communes → condition → réactions de la branche choisie.
La première erreur arrête le run. Ce fichier ne touche jamais la base de données.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from app.engine.node import ExecutionContext
from app.engine.registry import NodeRegistry
from app.engine.resolver import Values, resolve
from app.engine.workflow import Condition, NodeRef, Operator, WorkflowDefinition
from app.models.run import RunStatus

# reçoit l'id d'un service ("gmail") et renvoie le token à utiliser
# async pour éviter de passer par le réseau
GetToken = Callable[[str], Awaitable[str]]

class ConditionError(Exception):
    """La condition ne peux pas être évaluée (ex: greater_than sur un text: temp > alice)"""

def _as_number(value: Any) -> float:
    """Convertit en nombre genre 12 en 12.0 ou alors lève ConditionError au dessus
    si c'est pas possible"""

    try:
        return float(value)
    except (TypeError, ValueError):
        # from None c'est pour faire en sorte que ça n'affiche que notre conditionerror
        # et pas d'autres
        raise ConditionError(f"{value!r} is not a number.") from None


def _equals(left: Any, right: Any, ignore_case: bool) -> bool:
    """Compare deux valeurs : en nombres si les deux le sont, sinon en texte"""

    try:
        return _as_number(left) == _as_number(right)
    except ConditionError:
        pass

    left, right = str(left), str(right)
    if ignore_case:
        left, right = left.lower(), right.lower()
    return left == right

def evaluate_condition(condition: Condition, values: Values) -> bool:
    """Résout les {{ }} de la condition puis renvoie le résultat du test."""

    left = resolve(condition.left, values)
    right = resolve(condition.right, values)
    operator = condition.operator

    if operator is Operator.GREATER_THAN:
        return _as_number(left) > _as_number(right)
    if operator is Operator.LESS_THAN:
        return _as_number(left) < _as_number(right)
    if operator is Operator.EQUALS:
        return _equals(left, right, condition.ignore_case)
    if operator is Operator.NOT_EQUALS:
        return not _equals(left, right, condition.ignore_case)

    left, right = str(left), str(right)
    if condition.ignore_case:
        left, right = left.lower(), right.lower()
    return right in left

async def _run_reaction(
    ref: NodeRef, registry: NodeRegistry, values: Values, get_token: GetToken
) -> dict[str, Any]:
    """Exécute une réaction et renvoie ce qu'elle publie.
    Si la réaction a un id, ses valeurs sont ajoutées à `values` pour les nodes suivants.
    """

    # récup la class du node
    node_class = registry.get(ref.type)

    # grand remplacement des ref par les vrais valeurs
    params = node_class.validate(resolve(ref.params, values))

    # token du service
    context = ExecutionContext(access_token=await get_token(node_class.service))

    outputs = await node_class().execute(params, context)

    # faut avoir une id pour être citée par ceux d'après donc check
    if ref.id is not None:
        values[ref.id] = outputs
    return outputs


@dataclass
class RunResult:
    """Résultat d'un run, que l'appelant enregistre dans la table `runs`."""

    status: RunStatus
    # un dict par node exécuté, dans l'ordre : type, id, outputs/error
    node_results: list[dict[str, Any]] = field(default_factory=list)
    # message de la premiere erreur
    error: str | None = None


async def _run_all_reactions(
        refs: list[NodeRef],
        registry: NodeRegistry,
        values: Values,
        get_token: GetToken,
        node_results: list[dict[str, Any]],
) -> None:
    """Exécute des réactions dans l'ordre et note chacune dans `result`.
    À la première erreur, la réaction est notée en échec et l'erreur remonte.
    """

    for ref in refs:
        try:
            outputs = await _run_reaction(ref, registry, values, get_token)
        except Exception as exc:
            node_results.append({"type": ref.type, "id": ref.id, "error": str(exc)})
            raise
        node_results.append({"type": ref.type, "id": ref.id, "outputs": outputs})


async def execute_workflow(
    defintion: WorkflowDefinition,
    trigger_outputs: dict[str, Any],
    registry: NodeRegistry,
    get_token: GetToken
) -> RunResult:
    """Fait tourner un workflow dont le trigger vient d'être détecté.
    Ne lève jamais d'erreur : un échec donne un RunResult en FAILED avec le message!!
    """

    values: Values = {"trigger": trigger_outputs}
    node_results: list[dict[str, Any]] = [
        {"type": defintion.trigger.type, "id": "trigger", "outputs": trigger_outputs}
    ]

    try:
        # d'abord les trucs de base
        await _run_all_reactions(defintion.reactions, registry, values, get_token, node_results)

        # la condition puis les reactions de la branche choisie
        condition = defintion.condition
        if condition is not None:
            matched = evaluate_condition(condition, values)
            node_results.append({"type": "condition", "result": matched})
            branch = condition.then if matched else condition.else_
            await _run_all_reactions(branch, registry, values, get_token, node_results)

    # qu'importe l'erreur, ça arrête le workflow
    except Exception as exc:
        return RunResult(RunStatus.FAILED, node_results, f"{type(exc).__name__}: {exc}")

    return RunResult(RunStatus.SUCCEEDED, node_results)
