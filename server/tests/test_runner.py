"""Tests de run_workflow : le run est bien enregistré dans la table `runs`."""

import asyncio
import uuid

from pydantic import BaseModel

from app.core.config import get_settings
from app.engine.node import Node, NodeKind
from app.engine.nodes import build_registry
from app.engine.runner import run_workflow
from app.models.run import RunStatus
from app.models.user import User
from app.models.workflow import Workflow


class TextParams(BaseModel):
    text: str


class FakeTrigger(Node):
    type = "test.trigger"
    kind = NodeKind.ACTION
    # service sans OAuth : ses nodes reçoivent un token factice
    service = "test"
    description = "Fake action."
    Params = TextParams
    outputs = ("title",)

    async def execute(self, params, context):
        return {}


class Echo(Node):
    """Renvoie son texte et le token reçu."""

    type = "test.echo"
    kind = NodeKind.REACTION
    service = "test"
    description = "Echo."
    Params = TextParams
    outputs = ("text", "token")

    async def execute(self, params, context):
        return {"text": params.text, "token": context.access_token}


REGISTRY = build_registry([FakeTrigger, Echo])


def make_workflow(db, text: str) -> Workflow:
    """Crée un utilisateur et un workflow trigger → Echo(text) en base."""
    user = User(email=f"{uuid.uuid4()}@test.dev")
    db.add(user)
    db.flush()
    definition = {
        "trigger": {"type": "test.trigger", "params": {"text": "x"}},
        "reactions": [{"type": "test.echo", "params": {"text": text}}],
    }
    workflow = Workflow(user_id=user.id, name="wf", definition=definition)
    db.add(workflow)
    db.flush()
    return workflow


def run(db, workflow: Workflow):
    """Lance run_workflow avec un trigger fictif."""
    coro = run_workflow(db, workflow, {"title": "Bug"}, REGISTRY, get_settings())
    return asyncio.run(coro)


def test_successful_run_is_saved(db):
    """Un run réussi est enregistré terminé, avec le résultat de chaque node."""
    workflow = make_workflow(db, "{{ trigger.title }}")
    run_row = run(db, workflow)

    db.refresh(run_row)
    assert run_row.workflow_id == workflow.id
    assert run_row.status is RunStatus.SUCCEEDED
    assert run_row.error is None
    assert run_row.finished_at is not None
    assert run_row.node_results[-1]["outputs"]["text"] == "Bug"


def test_service_without_oauth_gets_fake_token(db):
    """Le service "test" n'a pas d'OAuth : le node reçoit un token factice <date>-test."""
    run_row = run(db, make_workflow(db, "hi"))
    assert run_row.node_results[-1]["outputs"]["token"].endswith("-test")


def test_failed_run_is_saved_with_error(db):
    """Un run en échec est enregistré FAILED avec le message d'erreur."""
    run_row = run(db, make_workflow(db, "{{ trigger.author }}"))

    db.refresh(run_row)
    assert run_row.status is RunStatus.FAILED
    assert run_row.error.startswith("MissingValueError")
    assert run_row.finished_at is not None