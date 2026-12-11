import uuid

import pytest
from sqlalchemy.exc import IntegrityError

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
