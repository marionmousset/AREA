from pydantic import BaseModel, Field

from app.connectors.calendar import (
    create_event_with_access_token,
    list_events_with_access_token,
)
from app.engine.node import ExecutionContext, Node, NodeKind, TriggerEvent

MAX_EVENTS = 100


class CalendarEventCreatedParams(BaseModel):
    calendar_id: str = Field(default="primary", min_length=1, max_length=255)
    query: str | None = Field(default=None, max_length=500)


class CalendarEventCreated(Node):
    type = "calendar.event_created"
    kind = NodeKind.ACTION
    service = "calendar"
    description = "Triggers when a Google Calendar event matches the configured query."
    Params = CalendarEventCreatedParams
    outputs = (
        "id",
        "summary",
        "description",
        "location",
        "html_link",
        "start",
        "end",
        "created",
        "updated",
    )

    async def execute(
        self,
        params: BaseModel,
        context: ExecutionContext,
    ) -> list[TriggerEvent]:
        if not isinstance(params, CalendarEventCreatedParams):
            raise TypeError("CalendarEventCreated requires CalendarEventCreatedParams.")

        result = list_events_with_access_token(
            context.access_token,
            calendar_id=params.calendar_id,
            query=params.query,
            max_results=MAX_EVENTS,
            page_token=None,
        )

        # une boîte par événement trouvé
        # aucun événement donc la boucle ne tourne pas donc []
        events = []
        for event in result["events"]:
            events.append(
                TriggerEvent(
                    # id de l'événement chez Google
                    id=event["id"],
                    # le dict de l'événement a déjà exactement les clés de `outputs`
                    outputs=event,
                )
            )
        return events


class CalendarCreateEventParams(BaseModel):
    calendar_id: str = Field(default="primary", min_length=1, max_length=255)
    summary: str = Field(min_length=1, max_length=500)
    start: str = Field(min_length=1, max_length=100)
    end: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    location: str | None = Field(default=None, max_length=1000)

class CalendarCreateEvent(Node):
    type = "calendar.create_event"
    kind = NodeKind.REACTION
    service = "calendar"
    description = "Create an event on the user's Google Calendar."
    Params = CalendarCreateEventParams
    outputs = ("event_id", "html_link")

    async def execute(
        self,
        params: BaseModel,
        context: ExecutionContext,
    ) -> dict[str, str]:
        if not isinstance(params, CalendarCreateEventParams):
            raise TypeError("CalendarCreateEvent requires CalendarCreateEventParams.")

        event = create_event_with_access_token(
            context.access_token,
            calendar_id=params.calendar_id,
            summary=params.summary,
            start=params.start,
            end=params.end,
            description=params.description,
            location=params.location,
        )
        return {
            "event_id": event["id"],
            "html_link": event["html_link"],
        }