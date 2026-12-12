import uuid
from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.connectors.calendar import list_events
from app.core.config import Settings
from app.models import HookEvent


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
) -> list[dict[str, Any]]:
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
    events = result["events"]
    if not events:
        return []

    statement = (
        insert(HookEvent)
        .values(
            [
                {
                    "workflow_id": workflow_id,
                    "external_event_id": event["id"],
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
    return [event for event in events if event["id"] in inserted_ids]
