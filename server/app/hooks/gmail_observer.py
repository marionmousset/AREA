import uuid
from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.connectors.gmail import list_messages
from app.core.config import Settings
from app.models import HookEvent, Workflow


def observe_gmail_messages(
    db: Session,
    user_id: uuid.UUID,
    workflow_id: uuid.UUID,
    settings: Settings,
    *,
    query: str | None = None,
    max_results: int = 100,
) -> list[dict[str, Any]]:
    """Return Gmail messages that have not been seen by this workflow.

    This function only records observed message IDs. It does not execute a workflow.
    The caller owns the transaction and must commit it.
    """
    workflow = db.get(Workflow, workflow_id)
    if workflow is None:
        raise ValueError(f"Workflow {workflow_id} does not exist.")

    result = list_messages(
        db,
        user_id,
        settings,
        query=query,
        max_results=max_results,
        page_token=None,
    )
    messages = result["messages"]
    if not workflow.gmail_initialized:
        if messages:
            statement = (
                insert(HookEvent)
                .values(
                    [
                        {
                            "workflow_id": workflow_id,
                            "external_event_id": message["id"],
                        }
                        for message in messages
                    ]
                )
                .on_conflict_do_nothing(
                    index_elements=["workflow_id", "external_event_id"],
                )
            )
            db.execute(statement)
        workflow.gmail_initialized = True
        return []

    if not messages:
        return []

    statement = (
        insert(HookEvent)
        .values(
            [
                {
                    "workflow_id": workflow_id,
                    "external_event_id": message["id"],
                }
                for message in messages
            ]
        )
        .on_conflict_do_nothing(
            index_elements=["workflow_id", "external_event_id"],
        )
        .returning(HookEvent.external_event_id)
    )
    inserted_ids = set(db.execute(statement).scalars().all())
    return [message for message in messages if message["id"] in inserted_ids]
