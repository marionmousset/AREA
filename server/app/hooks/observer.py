import asyncio
import uuid

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.engine.node import ExecutionContext, TriggerEvent
from app.engine.registry import NodeRegistry
from app.engine.workflow import NodeRef
from app.hooks.oauth_tokens import get_hook_access_token
from app.models import HookEvent
from app.models.workflow import Workflow


def observe(
    db: Session,
    workflow_id: uuid.UUID,
    events: list[TriggerEvent],
) -> list[TriggerEvent]:
    """Record new trigger event IDs and return only the events inserted."""
    if not events:
        return []

    statement = (
        insert(HookEvent)
        .values(
            [
                {
                    "workflow_id": workflow_id,
                    "external_event_id": event.id,
                }
                for event in events
            ]
        )
        .on_conflict_do_nothing(
            index_elements=["workflow_id", "external_event_id"],
        )
        .returning(HookEvent.external_event_id)
    )
    inserted_ids = set(db.execute(statement).scalars().all())
    return [event for event in events if event.id in inserted_ids]


def observe_trigger(
    db: Session,
    workflow: Workflow,
    trigger: NodeRef,
    registry: NodeRegistry,
    settings: Settings,
) -> list[TriggerEvent]:
    """Execute a trigger node and return only newly observed events."""
    node_class = registry.get(trigger.type)
    params = node_class.validate(trigger.params)

    if settings.oauth_provider(node_class.service) is None:
        access_token = ""
    else:
        access_token = get_hook_access_token(
            db,
            workflow.user_id,
            node_class.service,
            settings,
        )

    events = asyncio.run(
        node_class().execute(
            params,
            ExecutionContext(access_token=access_token),
        )
    )
    if not isinstance(events, list):
        raise TypeError(f"{trigger.type} must return a list of TriggerEvent.")

    observed = observe(db, workflow.id, events)
    if node_class.initial_poll_marks_seen and not workflow.trigger_initialized:
        workflow.trigger_initialized = True
        return []
    return observed
