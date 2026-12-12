import uuid

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.engine.node import TriggerEvent
from app.models import HookEvent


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