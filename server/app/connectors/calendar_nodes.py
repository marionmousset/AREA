from typing import Any

from pydantic import BaseModel, Field

from app.connectors.calendar import (
    CalendarAPIError,
    create_event_with_access_token,
    list_events,
)
from app.engine.node import ExecutionContext, Node, NodeKind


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
        context: dict[str, Any],
    ) -> dict[str, str]:
        if not isinstance(params, CalendarEventCreatedParams):
            raise TypeError("CalendarEventCreated requires CalendarEventCreatedParams.")

        result = list_events(
            context["db"],
            context["user_id"],
            context["settings"],
            calendar_id=params.calendar_id,
            query=params.query,
            max_results=1,
            page_token=None,
        )
        events = result["events"]
        if not events:
            raise CalendarAPIError(
                404,
                "calendar_no_event",
                "No Calendar event matched the query.",
            )
        return events[0]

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