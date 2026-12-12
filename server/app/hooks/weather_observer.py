import asyncio
import uuid

from sqlalchemy.orm import Session

from app.engine.node import ExecutionContext, TriggerEvent
from app.engine.nodes.weather_nodes import TemperatureAbove
from app.hooks.observer import observe


def observe_weather(
    db: Session,
    workflow_id: uuid.UUID,
    *,
    city: str,
    threshold: float,
) -> list[TriggerEvent]:
    """Detect a weather trigger and record only newly observed event IDs."""
    params = TemperatureAbove.Params(city=city, threshold=threshold)
    events = asyncio.run(
        TemperatureAbove().execute(
            params,
            ExecutionContext(access_token=""),
        )
    )
    return observe(db, workflow_id, events)