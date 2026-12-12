import uuid
from types import SimpleNamespace

from app.engine.node import TriggerEvent
from app.engine.nodes import build_registry
from app.hooks.poller import poll_once


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class FakeDB:
    def __init__(self, workflows):
        self.workflows = workflows
        self.rollback_calls = 0
        self.commit_calls = 0

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def scalars(self, statement):
        return FakeResult(self.workflows)

    def rollback(self):
        self.rollback_calls += 1

    def commit(self):
        self.commit_calls += 1


def workflow(trigger_type, params):
    return SimpleNamespace(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        definition={
            "trigger": {"type": trigger_type, "params": params},
            "reactions": [
                {
                    "type": "gmail.send_email",
                    "params": {
                        "to": "recipient@example.com",
                        "subject": "Test",
                        "body": "Body",
                    },
                }
            ],
        },
    )


def test_poll_once_dispatches_gmail_and_runs_each_new_message(monkeypatch):
    wf = workflow("gmail.newemail", {"query": "in:inbox"})
    db = FakeDB([wf])
    calls = []

    monkeypatch.setattr(
        "app.hooks.poller.observe_gmail_messages",
        lambda db, user_id, workflow_id, settings, **kwargs: calls.append(
            ("observe", db, user_id, workflow_id, kwargs)
        )
        or [TriggerEvent(id="message-1", outputs={"id": "message-1"})],
    )

    async def fake_run_workflow(db, workflow, outputs, registry, settings):
        calls.append(("run", db, workflow, outputs))

    monkeypatch.setattr("app.hooks.poller.run_workflow", fake_run_workflow)

    triggered = poll_once(
        session_factory=lambda: db,
        registry=build_registry(),
        settings=object(),
    )

    assert triggered == 1
    assert calls[0][0] == "observe"
    assert calls[0][-1] == {"query": "in:inbox", "max_results": 100}
    assert calls[1][0] == "run"
    assert calls[1][-1] == {"id": "message-1"}


def test_poll_once_dispatches_calendar(monkeypatch):
    wf = workflow("calendar.event_created", {"calendar_id": "work", "query": "planning"})
    db = FakeDB([wf])
    calls = []

    monkeypatch.setattr(
        "app.hooks.poller.observe_calendar_events",
        lambda db, user_id, workflow_id, settings, **kwargs: calls.append(kwargs)
        or [TriggerEvent(id="event-1", outputs={"id": "event-1"})],
    )

    async def fake_run_workflow(db, workflow, outputs, registry, settings):
        calls.append(outputs)

    monkeypatch.setattr("app.hooks.poller.run_workflow", fake_run_workflow)

    triggered = poll_once(
        session_factory=lambda: db,
        registry=build_registry(),
        settings=object(),
    )

    assert triggered == 1
    assert calls == [
        {
            "calendar_id": "work",
            "query": "planning",
            "max_results": 100,
        },
        {"id": "event-1"},
    ]


def test_poll_once_dispatches_weather(monkeypatch):
    wf = workflow("weather.temperature_above", {"city": "Rennes", "threshold": 20})
    db = FakeDB([wf])
    calls = []

    monkeypatch.setattr(
        "app.hooks.poller.observe_weather",
        lambda db, workflow_id, **kwargs: calls.append(kwargs)
        or [
            TriggerEvent(
                id="Rennes-2026-12-12",
                outputs={"city": "Rennes", "temperature": 25.0},
            )
        ],
    )

    async def fake_run_workflow(db, workflow, outputs, registry, settings):
        calls.append(outputs)

    monkeypatch.setattr("app.hooks.poller.run_workflow", fake_run_workflow)

    triggered = poll_once(
        session_factory=lambda: db,
        registry=build_registry(),
        settings=object(),
    )

    assert triggered == 1
    assert calls == [
        {"city": "Rennes", "threshold": 20.0},
        {"city": "Rennes", "temperature": 25.0},
    ]


def test_poll_once_keeps_polling_after_one_workflow_fails(monkeypatch):
    bad = workflow("gmail.newemail", {"query": "in:inbox"})
    good = workflow("gmail.newemail", {"query": "from:sender@example.com"})
    db = FakeDB([bad, good])
    observed_queries = []

    def observe(db, user_id, workflow_id, settings, *, query, max_results):
        if query == "in:inbox":
            raise RuntimeError("Gmail unavailable")
        observed_queries.append(query)
        return []

    monkeypatch.setattr("app.hooks.poller.observe_gmail_messages", observe)

    triggered = poll_once(
        session_factory=lambda: db,
        registry=build_registry(),
        settings=object(),
    )

    assert triggered == 0
    assert db.rollback_calls == 1
    assert db.commit_calls == 1
    assert observed_queries == ["from:sender@example.com"]
