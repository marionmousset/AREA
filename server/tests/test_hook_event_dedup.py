import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy.exc import IntegrityError

from app.engine.node import TriggerEvent
from app.engine.nodes import build_registry
from app.engine.workflow import NodeRef
from app.hooks.observer import observe_trigger
from app.models import HookEvent, User, Workflow


def make_workflow(db):
    user = User(email=f"{uuid.uuid4()}@test.dev")
    db.add(user)
    db.flush()
    wf = Workflow(user_id=user.id, name="wf", definition={})
    db.add(wf)
    db.flush()
    return wf


class FakeResult:
    def __init__(self, inserted_ids):
        self.inserted_ids = inserted_ids

    def scalars(self):
        return self

    def all(self):
        return self.inserted_ids


class FakeDB:
    def __init__(self, inserted_ids):
        self.inserted_ids = inserted_ids

    def execute(self, statement):
        return FakeResult(self.inserted_ids)


class FakeSettings:
    def oauth_provider(self, service):
        return None if service == "weather" else object()


def test_same_event_twice_is_rejected(db):
    wf = make_workflow(db)
    db.add(HookEvent(workflow_id=wf.id, external_event_id="calendar-event-123"))
    db.flush()

    db.add(HookEvent(workflow_id=wf.id, external_event_id="calendar-event-123"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_same_event_on_two_workflows_is_allowed(db):
    wf1 = make_workflow(db)
    wf2 = make_workflow(db)
    db.add(HookEvent(workflow_id=wf1.id, external_event_id="calendar-event-123"))
    db.add(HookEvent(workflow_id=wf2.id, external_event_id="calendar-event-123"))
    db.flush()


def test_generic_observer_returns_only_inserted_events(monkeypatch):
    events = [
        TriggerEvent(id="message-1", outputs={"id": "message-1"}),
        TriggerEvent(id="message-2", outputs={"id": "message-2"}),
    ]
    contexts = []

    async def fake_execute(self, params, context):
        contexts.append(context)
        return events

    monkeypatch.setattr("app.engine.nodes.gmail_nodes.GmailNewEmail.execute", fake_execute)
    monkeypatch.setattr(
        "app.hooks.observer.get_hook_access_token",
        lambda *args: "access-token",
    )

    workflow = SimpleNamespace(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        trigger_initialized=True,
    )
    trigger = NodeRef(type="gmail.newemail", params={"query": "in:inbox"})
    observed = observe_trigger(
        FakeDB(["message-2"]),
        workflow,
        trigger,
        build_registry(),
        FakeSettings(),
    )

    assert observed == [events[1]]
    assert contexts[0].access_token == "access-token"


def test_generic_observer_initial_poll_marks_existing_events_seen(monkeypatch):
    events = [
        TriggerEvent(id="message-1", outputs={"id": "message-1"}),
        TriggerEvent(id="message-2", outputs={"id": "message-2"}),
    ]
    monkeypatch.setattr(
        "app.engine.nodes.gmail_nodes.GmailNewEmail.execute",
        lambda *args: _async_result(events),
    )
    monkeypatch.setattr(
        "app.hooks.observer.get_hook_access_token",
        lambda *args: "access-token",
    )

    workflow = SimpleNamespace(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        trigger_initialized=False,
    )
    trigger = NodeRef(type="gmail.newemail", params={"query": "in:inbox"})
    db = FakeDB(["message-1"])

    assert observe_trigger(db, workflow, trigger, build_registry(), FakeSettings()) == []
    assert workflow.trigger_initialized is True

    db.inserted_ids = ["message-2"]
    assert observe_trigger(db, workflow, trigger, build_registry(), FakeSettings()) == [events[1]]


def test_generic_observer_uses_empty_token_for_non_oauth_trigger(monkeypatch):
    event = TriggerEvent(
        id="Rennes-2026-12-12",
        outputs={"city": "Rennes", "temperature": 25.0},
    )
    contexts = []

    async def fake_execute(self, params, context):
        contexts.append(context)
        return [event]

    monkeypatch.setattr(
        "app.engine.nodes.weather_nodes.TemperatureAbove.execute",
        fake_execute,
    )
    workflow = SimpleNamespace(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        trigger_initialized=True,
    )
    trigger = NodeRef(
        type="weather.temperature_above",
        params={"city": "Rennes", "threshold": 20},
    )

    observed = observe_trigger(
        FakeDB([event.id]),
        workflow,
        trigger,
        build_registry(),
        FakeSettings(),
    )

    assert observed == [event]
    assert contexts[0].access_token == ""


async def _async_result(value):
    return value
