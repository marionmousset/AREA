"""Poll enabled workflows and execute their trigger actions."""

import asyncio
import logging
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.log import configure_logging
from app.db.session import SessionLocal
from app.engine.nodes import build_registry
from app.engine.registry import NodeRegistry
from app.engine.runner import run_workflow
from app.engine.validation import validate_workflow
from app.engine.workflow import WorkflowDefinition
from app.hooks.calendar_observer import observe_calendar_events
from app.hooks.gmail_observer import observe_gmail_messages
from app.hooks.weather_observer import observe_weather
from app.models.workflow import Workflow

logger = logging.getLogger(__name__)

SessionFactory = Callable[[], Session]


def _poll_workflow(
    db: Session,
    workflow: Workflow,
    registry: NodeRegistry,
    settings: Settings,
) -> int:
    definition = WorkflowDefinition.model_validate(workflow.definition)
    validate_workflow(definition, registry)
    trigger = definition.trigger

    if trigger.type == "gmail.newemail":
        params = registry.get(trigger.type).validate(trigger.params)
        outputs = observe_gmail_messages(
            db,
            workflow.user_id,
            workflow.id,
            settings,
            query=params.query,
            max_results=100,
        )
    elif trigger.type == "calendar.event_created":
        params = registry.get(trigger.type).validate(trigger.params)
        outputs = observe_calendar_events(
            db,
            workflow.user_id,
            workflow.id,
            settings,
            calendar_id=params.calendar_id,
            query=params.query,
            max_results=100,
        )
    elif trigger.type == "weather.temperature_above":
        params = registry.get(trigger.type).validate(trigger.params)
        outputs = observe_weather(
            db,
            workflow.id,
            city=params.city,
            threshold=params.threshold,
        )
    else:
        return 0

    for event in outputs:
        asyncio.run(run_workflow(db, workflow, event.outputs, registry, settings))
    if not outputs:
        db.commit()
    return len(outputs)


def poll_once(
    *,
    session_factory: SessionFactory = SessionLocal,
    registry: NodeRegistry | None = None,
    settings: Settings | None = None,
) -> int:
    """Poll all enabled workflows once and return the number of triggered runs."""
    settings = settings or get_settings()
    registry = registry or build_registry()
    triggered = 0

    with session_factory() as db:
        workflows = db.scalars(select(Workflow).where(Workflow.enabled.is_(True))).all()
        for workflow in workflows:
            try:
                triggered += _poll_workflow(db, workflow, registry, settings)
            except Exception:
                db.rollback()
                logger.exception(
                    "Workflow polling failed",
                    extra={"workflow_id": str(workflow.id)},
                )

    return triggered


async def poll_forever(
    interval_seconds: int | None = None,
) -> None:
    """Run poll_once periodically without blocking the event loop."""
    interval_seconds = interval_seconds or get_settings().poll_interval_seconds
    while True:
        triggered = await asyncio.to_thread(poll_once)
        logger.info("Workflow poll completed", extra={"triggered": triggered})
        await asyncio.sleep(interval_seconds)


def main() -> None:
    settings = get_settings()
    configure_logging(settings)
    asyncio.run(poll_forever(settings.poll_interval_seconds))


if __name__ == "__main__":
    main()
