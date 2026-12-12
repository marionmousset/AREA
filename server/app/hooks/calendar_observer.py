import uuid

from sqlalchemy.orm import Session

from app.connectors.calendar import list_events
from app.core.config import Settings
from app.engine.node import TriggerEvent
from app.hooks.observer import observe


def observe_calendar_events(
    db: Session,
    user_id: uuid.UUID,
    workflow_id: uuid.UUID,
    settings: Settings,
    *,
    calendar_id: str = "primary",
    query: str | None = None,
    max_results: int = 100,
    time_min: str | None = None,
    updated_min: str | None = None,
) -> list[TriggerEvent]:
    """Return Calendar events that have not been seen by this workflow.

    This function only records observed event IDs. It does not execute a workflow.
    The caller owns the transaction and must commit it.
    """
    result = list_events(
        db,
        user_id,
        settings,
        calendar_id=calendar_id,
        query=query,
        max_results=max_results,
        page_token=None,
        time_min=time_min,
        updated_min=updated_min,
    )
    events = [
        TriggerEvent(id=event["id"], outputs=event)
        for event in result["events"]
    ]
    return observe(db, workflow_id, events)
