"""Tests de l'exécuteur : ordre des nodes, condition, arrêt à la première erreur."""

import asyncio

import pytest
from pydantic import BaseModel

from app.engine.executor import execute_workflow
from app.engine.node import Node, NodeKind
from app.engine.nodes import build_registry
from app.engine.workflow import WorkflowDefinition
from app.models.run import RunStatus


class TextParams(BaseModel):
    text: str


class FakeTrigger(Node):
    type = "fake.trigger"
    kind = NodeKind.ACTION
    service = "fake"
    description = "Fake action."
    Params = TextParams
    outputs = ("title", "temperature")

    async def execute(self, params, context):
        return {}


class Echo(Node):
    """Réaction qui renvoie son texte et le token reçu : permet de vérifier ce qu'elle a reçu."""

    type = "fake.echo"
    kind = NodeKind.REACTION
    service = "fake"
    description = "Echo."
    Params = TextParams
    outputs = ("text", "token")

    async def execute(self, params, context):
        return {"text": params.text, "token": context.access_token}


class Broken(Node):
    """Réaction qui plante toujours, comme une API en panne."""

    type = "fake.broken"
    kind = NodeKind.REACTION
    service = "fake"
    description = "Broken."
    Params = TextParams
    outputs = ()

    async def execute(self, params, context):
        raise RuntimeError("API down")


REGISTRY = build_registry([FakeTrigger, Echo, Broken])
TRIGGER_OUTPUTS = {"title": "Urgent: login", "temperature": 12}


async def fake_token(service: str) -> str:
    """Remplace la vraie récupération de token : renvoie un token reconnaissable."""
    return f"token-{service}"


def run(definition: dict):
    """Valide la définition puis lance le workflow avec le trigger fictif."""
    workflow = WorkflowDefinition.model_validate(definition)
    return asyncio.run(execute_workflow(workflow, TRIGGER_OUTPUTS, REGISTRY, fake_token))


def echo(text: str, id: str | None = None) -> dict:
    """Une réaction Echo, avec un id si on veut la citer ensuite."""
    return {"type": "fake.echo", "id": id, "params": {"text": text}}


def condition(left, operator, right, then, else_=(), ignore_case=False) -> dict:
    """Une condition dont chaque branche renvoie un texte reconnaissable."""
    return {
        "left": left,
        "operator": operator,
        "right": right,
        "ignore_case": ignore_case,
        "then": [echo(t) for t in then],
        "else": [echo(t) for t in else_],
    }


def texts(result) -> list[str]:
    """Les textes publiés par les réactions Echo, dans l'ordre d'exécution."""
    return [r["outputs"]["text"] for r in result.node_results if r.get("type") == "fake.echo"]


TRIGGER = {"type": "fake.trigger", "params": {"text": "x"}}


def test_reactions_run_in_order_with_references():
    """Les réactions tournent dans l'ordre et lisent ce que les précédentes ont publié."""
    result = run(
        {
            "trigger": TRIGGER,
            "reactions": [echo("{{ trigger.title }}", id="first"), echo("{{ first.text }}!")],
        }
    )
    assert result.status is RunStatus.SUCCEEDED
    assert result.error is None
    assert texts(result) == ["Urgent: login", "Urgent: login!"]


def test_reaction_receives_token_of_its_service():
    """Le contexte contient le token du service du node."""
    result = run({"trigger": TRIGGER, "reactions": [echo("hi")]})
    assert result.node_results[-1]["outputs"]["token"] == "token-fake"


@pytest.mark.parametrize(
    ("operator", "right", "expected"),
    [
        ("greater_than", 10, ["hot"]),
        ("less_than", 10, ["cold"]),
        # 12 (nombre) égale "12.0" : comparé en nombres
        ("equals", "12.0", ["hot"]),
        ("not_equals", 12, ["cold"]),
    ],
)
def test_condition_picks_branch(operator, right, expected):
    """La condition choisit then si elle est vraie, else sinon."""
    cond = condition("{{ trigger.temperature }}", operator, right, ["hot"], ["cold"])
    result = run({"trigger": TRIGGER, "condition": cond})
    assert result.status is RunStatus.SUCCEEDED
    assert texts(result) == expected


@pytest.mark.parametrize(("ignore_case", "expected"), [(False, ["no"]), (True, ["yes"])])
def test_contains_respects_ignore_case(ignore_case, expected):
    """"Urgent" ne contient "urgent" que si ignore_case est activé."""
    cond = condition("{{ trigger.title }}", "contains", "urgent", ["yes"], ["no"], ignore_case)
    result = run({"trigger": TRIGGER, "condition": cond})
    assert texts(result) == expected


def test_first_error_stops_the_run():
    """Une réaction qui plante arrête le run : les suivantes ne tournent pas."""
    broken = {"type": "fake.broken", "params": {"text": "x"}}
    result = run({"trigger": TRIGGER, "reactions": [echo("before"), broken, echo("after")]})
    assert result.status is RunStatus.FAILED
    assert result.error == "RuntimeError: API down"
    assert texts(result) == ["before"]
    assert result.node_results[-1] == {"type": "fake.broken", "id": None, "error": "API down"}


@pytest.mark.parametrize(
    ("definition", "error"),
    [
        # valeur non publiée par le trigger
        ({"reactions": [echo("{{ trigger.author }}")]}, "MissingValueError"),
        # greater_than sur un texte
        (
            {"condition": condition("{{ trigger.title }}", "greater_than", 1, ["x"])},
            "ConditionError",
        ),
    ],
)
def test_run_fails_with_clear_error(definition, error):
    """Les erreurs du moteur donnent un run FAILED avec le nom de l'erreur."""
    result = run({"trigger": TRIGGER, **definition})
    assert result.status is RunStatus.FAILED
    assert result.error.startswith(error)