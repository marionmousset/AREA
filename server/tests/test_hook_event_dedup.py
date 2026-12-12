import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy.exc import IntegrityError

from app.hooks.calendar_observer import observe_calendar_events
from app.hooks.gmail_observer import observe_gmail_messages
from app.models import HookEvent, User, Workflow


def make_workflow(db):
    user = User(email=f"{uuid.uuid4()}@test.dev")
    db.add(user)
    db.flush()
    wf = Workflow(user_id=user.id, name="wf", definition={})
    db.add(wf)
    db.flush()
    return wf


def test_same_event_twice_is_rejected(db):
    """Un même event externe reçu deux fois pour un workflow n'est enregistré qu'une fois :
    le hook ne déclenche pas l'action en double."""
    wf = make_workflow(db)
    db.add(HookEvent(workflow_id=wf.id, external_event_id="calendar-event-123"))
    db.flush()

    db.add(HookEvent(workflow_id=wf.id, external_event_id="calendar-event-123"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_same_event_on_two_workflows_is_allowed(db):
    """La contrainte porte sur le couple (workflow_id, external_event_id) :
    le même event peut déclencher plusieurs workflows différents."""
    wf1 = make_workflow(db)
    wf2 = make_workflow(db)
    db.add(HookEvent(workflow_id=wf1.id, external_event_id="calendar-event-123"))
    db.add(HookEvent(workflow_id=wf2.id, external_event_id="calendar-event-123"))
    db.flush()


def test_gmail_observer_returns_only_inserted_messages(monkeypatch):
    messages = [
        {
            "id": "message-1",
            "thread_id": "thread-1",
            "sender": "sender@example.com",
            "subject": "First",
            "body": "Body",
        },
        {
            "id": "message-2",
            "thread_id": "thread-2",
            "sender": "sender@example.com",
            "subject": "Second",
            "body": "Body",
        },
    ]
    monkeypatch.setattr(
        "app.hooks.gmail_observer.list_messages",
        lambda *args, **kwargs: {"messages": messages},
    )

    class FakeResult:
        def scalars(self):
            return self

        def all(self):
            return ["message-2"]

    class FakeDB:
        def execute(self, statement):
            return FakeResult()

        def get(self, model, object_id):
            return SimpleNamespace(gmail_initialized=True)

    observed = observe_gmail_messages(
        FakeDB(),
        uuid.uuid4(),
        uuid.uuid4(),
        object(),
    )

    assert observed == [messages[1]]


def test_gmail_observer_returns_only_unseen_messages(db, monkeypatch):
    wf = make_workflow(db)
    user = db.get(User, wf.user_id)
    assert user is not None
    messages = [
        {
            "id": "message-1",
            "thread_id": "thread-1",
            "sender": "sender@example.com",
            "subject": "First",
            "body": "Body",
        }
    ]
    wf.gmail_initialized = True
    monkeypatch.setattr(
        "app.hooks.gmail_observer.list_messages",
        lambda *args, **kwargs: {"messages": messages},
    )

    observed = observe_gmail_messages(
        db,
        user.id,
        wf.id,
        object(),
        query="in:inbox",
    )
    repeated = observe_gmail_messages(
        db,
        user.id,
        wf.id,
        object(),
        query="in:inbox",
    )

    assert observed == messages
    assert repeated == []


def test_gmail_observer_initial_poll_marks_existing_messages_seen(monkeypatch):
    workflow = SimpleNamespace(gmail_initialized=False)
    messages = [
        {
            "id": f"message-{index}",
            "thread_id": f"thread-{index}",
            "sender": "sender@example.com",
            "subject": f"Message {index}",
            "body": "Body",
        }
        for index in range(100)
    ]

    class FakeResult:
        def scalars(self):
            return self

        def all(self):
            return ["message-new"]

    class FakeDB:
        def __init__(self):
            self.execute_calls = 0

        def get(self, model, object_id):
            return workflow

        def execute(self, statement):
            self.execute_calls += 1
            if self.execute_calls == 1:
                return None
            return FakeResult()

    fake_db = FakeDB()
    monkeypatch.setattr(
        "app.hooks.gmail_observer.list_messages",
        lambda *args, **kwargs: {"messages": messages},
    )

    observed = observe_gmail_messages(
        fake_db,
        uuid.uuid4(),
        uuid.uuid4(),
        object(),
        query="in:inbox",
    )

    assert observed == []
    assert workflow.gmail_initialized is True

    new_message = {
        "id": "message-new",
        "thread_id": "thread-new",
        "sender": "sender@example.com",
        "subject": "New",
        "body": "Body",
    }
    messages.append(new_message)

    observed = observe_gmail_messages(
        fake_db,
        uuid.uuid4(),
        uuid.uuid4(),
        object(),
        query="in:inbox",
    )

    assert observed == [new_message]


def test_calendar_observer_returns_only_inserted_events(monkeypatch):
    events = [
        {
            "id": "event-1",
            "summary": "Existing",
            "description": "",
            "location": "",
            "html_link": "",
            "start": "2026-12-11T10:00:00Z",
            "end": "2026-12-11T11:00:00Z",
            "created": "2026-12-10T10:00:00Z",
            "updated": "2026-12-10T10:00:00Z",
        },
        {
            "id": "event-2",
            "summary": "New",
            "description": "",
            "location": "",
            "html_link": "",
            "start": "2026-12-12T10:00:00Z",
            "end": "2026-12-12T11:00:00Z",
            "created": "2026-12-11T16:00:00Z",
            "updated": "2026-12-11T16:00:00Z",
        },
    ]
    monkeypatch.setattr(
        "app.hooks.calendar_observer.list_events",
        lambda *args, **kwargs: {"events": events},
    )

    class FakeResult:
        def scalars(self):
            return self

        def all(self):
            return ["event-2"]

    class FakeDB:
        def execute(self, statement):
            return FakeResult()

    observed = observe_calendar_events(
        FakeDB(),
        uuid.uuid4(),
        uuid.uuid4(),
        object(),
    )

    assert observed == [events[1]]
