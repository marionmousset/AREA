"""Tests de la validation d'un workflow : la forme (workflow.py) puis le
registre (validation.py)."""

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError

from app.engine.node import Node, NodeKind
from app.engine.nodes import build_registry
from app.engine.validation import WorkflowValidationError, validate_workflow
from app.engine.workflow import WorkflowDefinition
from app.main import create_app


class TitleParams(BaseModel):
    title: str


class FakeTrigger(Node):
    type = "fake.trigger"
    kind = NodeKind.ACTION
    service = "fake"
    description = "Fake action."
    Params = TitleParams
    outputs = ("title",)

    async def execute(self, params, context):
        return {}


class FakeReaction(Node):
    type = "fake.reaction"
    kind = NodeKind.REACTION
    service = "fake"
    description = "Fake reaction."
    Params = TitleParams
    outputs = ("url",)

    async def execute(self, params, context):
        return {}


# registre de test : un trigger et une réaction, indépendants des vrais services
REGISTRY = build_registry([FakeTrigger, FakeReaction])
TRIGGER = {"type": "fake.trigger", "params": {"title": "t"}}
REACTION = {"type": "fake.reaction", "params": {"title": "r"}}


def condition(then, else_):
    """Construit une condition JSON avec les branches données."""
    return {
        "left": "{{ trigger.title }}",
        "operator": "contains",
        "right": "x",
        "then": then,
        "else": else_,
    }


def test_simple_area_is_valid():
    """Un trigger et une seule réaction : le plus petit workflow possible."""
    WorkflowDefinition.model_validate({"trigger": TRIGGER, "reactions": [REACTION]})


def test_condition_right_after_trigger_is_valid():
    """trigger -> condition -> réaction A ou B, sans réaction commune avant."""
    WorkflowDefinition.model_validate(
        {"trigger": TRIGGER, "condition": condition([REACTION], [REACTION])}
    )


def test_many_reactions_are_valid():
    """Le modèle n'impose aucun maximum de réactions."""
    WorkflowDefinition.model_validate({"trigger": TRIGGER, "reactions": [REACTION] * 10})


def test_workflow_without_reaction_is_rejected():
    """Un workflow qui ne fait rien est refusé."""
    with pytest.raises(ValidationError, match="at least one reaction"):
        WorkflowDefinition.model_validate({"trigger": TRIGGER})


def test_condition_with_two_empty_branches_is_rejected():
    """Une branche peut être vide, pas les deux."""
    with pytest.raises(ValidationError, match="non-empty branch"):
        WorkflowDefinition.model_validate({"trigger": TRIGGER, "condition": condition([], [])})


def test_nested_condition_is_rejected():
    """Une condition dans une branche est un champ inconnu : refusée par extra="forbid"."""
    nested = {**REACTION, "condition": condition([REACTION], [])}
    with pytest.raises(ValidationError):
        WorkflowDefinition.model_validate(
            {"trigger": TRIGGER, "condition": condition([nested], [])}
        )


def test_valid_workflow_passes_registry_checks():
    """Types connus, bons kinds et params valides : aucune erreur."""
    definition = WorkflowDefinition.model_validate(
        {"trigger": TRIGGER, "reactions": [REACTION], "condition": condition([REACTION], [])}
    )
    validate_workflow(definition, REGISTRY)


def test_all_registry_errors_are_reported_with_their_location():
    """Type inconnu, mauvais kind et params invalides : toutes les erreurs, chacune localisée."""
    definition = WorkflowDefinition.model_validate(
        {
            # une réaction utilisée comme trigger
            "trigger": REACTION,
            "reactions": [
                # type qui n'existe pas
                {"type": "fake.nope"},
                # param obligatoire manquant
                {"type": "fake.reaction", "params": {}},
            ],
        }
    )
    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(definition, REGISTRY)

    locations = [error["field"] for error in exc.value.errors]
    assert locations == ["trigger", "reactions.0", "reactions.1.params.title"]


def test_validation_error_is_returned_as_common_error_model():
    """Une WorkflowValidationError levée par une route devient une 422 au format d'erreur commun."""
    app = create_app()

    # route temporaire, qui n'existe que dans ce test : elle lève l'erreur comme
    # le fera la sauvegarde
    @app.get("/test-invalid-workflow")
    async def invalid_workflow():
        raise WorkflowValidationError([{"field": "trigger", "message": "Unknown node type"}])

    response = TestClient(app).get("/test-invalid-workflow")

    assert response.status_code == 422
    assert response.json() == {
        "code": "invalid_workflow",
        "message": "Workflow is invalid.",
        "details": [{"field": "trigger", "message": "Unknown node type"}],
    }


def reaction(params=None, id=None):
    """Construit une réaction JSON, avec un id et des params optionnels."""
    ref = {"type": "fake.reaction", "params": {"title": "r", **(params or {})}}
    if id:
        ref["id"] = id
    return ref


def reference_errors(workflow):
    """Valide le workflow et renvoie la liste des emplacements en erreur (vide si valide)."""
    definition = WorkflowDefinition.model_validate(workflow)
    try:
        validate_workflow(definition, REGISTRY)
    except WorkflowValidationError as exc:
        return [error["field"] for error in exc.errors]
    return []


def test_references_to_previous_nodes_are_accepted():
    """Le trigger et une réaction précédente (via son id) peuvent être cités."""
    workflow = {
        "trigger": TRIGGER,
        "reactions": [
            reaction(id="issue"),
            reaction({"title": "{{ trigger.title }} {{ issue.url }}"}),
        ],
    }
    assert reference_errors(workflow) == []


def test_unknown_key_is_rejected():
    """Une clé que le node ne déclare pas dans ses outputs est refusée."""
    workflow = {"trigger": TRIGGER, "reactions": [reaction({"title": "{{ trigger.subjet }}"})]}
    assert reference_errors(workflow) == ["reactions.0.params"]


def test_reference_to_a_later_node_is_rejected():
    """Une réaction ne peut pas citer une réaction qui s'exécute après elle."""
    workflow = {
        "trigger": TRIGGER,
        "reactions": [reaction({"title": "{{ later.url }}"}), reaction(id="later")],
    }
    assert reference_errors(workflow) == ["reactions.0.params"]


def test_reference_to_the_other_branch_is_rejected():
    """La branche else ne voit pas ce que publie then : une seule des deux s'exécute."""
    workflow = {
        "trigger": TRIGGER,
        "condition": condition([reaction(id="alert")], [reaction({"title": "{{ alert.url }}"})]),
    }
    assert reference_errors(workflow) == ["condition.else.0.params"]


def test_trigger_cannot_reference_anything():
    """Rien ne s'exécute avant le trigger : aucune référence possible dans ses params."""
    workflow = {
        "trigger": {"type": "fake.trigger", "params": {"title": "{{ trigger.title }}"}},
        "reactions": [reaction()],
    }
    assert reference_errors(workflow) == ["trigger.params"]


def test_malformed_reference_is_rejected():
    """Un {{ }} qui n'est pas de la forme node.key est refusé, pas ignoré."""
    workflow = {"trigger": TRIGGER, "reactions": [reaction({"title": "{{ oops }}"})]}
    assert reference_errors(workflow) == ["reactions.0.params"]


def test_condition_operands_are_checked():
    """left et right de la condition sont vérifiés comme des params."""
    bad = condition([reaction()], [])
    bad["right"] = "{{ nope.value }}"
    assert reference_errors({"trigger": TRIGGER, "condition": bad}) == ["condition.right"]


def test_branch_reactions_are_checked_without_common_reactions():
    """trigger -> condition -> branches : les réactions des branches sont bien vérifiées.

    Non-régression : l'ancienne version ne vérifiait pas les branches et plantait
    quand il n'y avait aucune réaction commune.
    """
    workflow = {"trigger": TRIGGER, "condition": condition([{"type": "fake.nope"}], [])}
    assert reference_errors(workflow) == ["condition.then.0"]


def test_duplicate_or_reserved_ids_are_rejected():
    """Un id doit être unique et ne peut pas être "trigger"."""
    for ids in (["a", "a"], ["trigger"]):
        with pytest.raises(ValidationError):
            WorkflowDefinition.model_validate(
                {"trigger": TRIGGER, "reactions": [reaction(id=i) for i in ids]}
            )
