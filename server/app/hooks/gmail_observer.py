import uuid

from sqlalchemy.orm import Session

from app.connectors.gmail import list_messages
from app.core.config import Settings
from app.engine.node import TriggerEvent
from app.hooks.observer import observe
from app.models import Workflow


def observe_gmail_messages(
    db: Session,
    user_id: uuid.UUID,
    workflow_id: uuid.UUID,
    settings: Settings,
    *,
    query: str | None = None,
    max_results: int = 100,
) -> list[TriggerEvent]:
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
    events = [
        TriggerEvent(
            id=message["id"],
            outputs={
                "id": message["id"],
                "thread_id": message["thread_id"],
                "sender": message["sender"],
                "subject": message["subject"],
                "body": message["body"],
            },
        )
        for message in result["messages"]
    ]
    if not workflow.gmail_initialized:
        observe(db, workflow_id, events)
        workflow.gmail_initialized = True
        return []

    return observe(db, workflow_id, events)
