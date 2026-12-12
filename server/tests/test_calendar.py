import asyncio
import uuid

from app.connectors.calendar import create_event_with_access_token, list_events
from app.engine.node import ExecutionContext
from app.engine.nodes.calendar_nodes import (
    MAX_EVENTS,
    CalendarCreateEvent,
    CalendarCreateEventParams,
    CalendarEventCreated,
    CalendarEventCreatedParams,
)


def test_create_event_calls_google_calendar_and_extracts_event(monkeypatch):
    requests = []

    class CalendarResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "id": "event-1",
                "summary": "Planning",
                "htmlLink": "https://calendar.example/event-1",
                "start": {"dateTime": "2026-12-12T10:00:00Z"},
                "end": {"dateTime": "2026-12-12T11:00:00Z"},
            }

    def fake_request(method, url, *, headers, params, json, timeout):
        requests.append((method, url, headers, params, json, timeout))
        return CalendarResponse()

    monkeypatch.setattr("app.connectors.calendar.httpx.request", fake_request)

    result = create_event_with_access_token(
        "calendar-access",
        calendar_id="work",
        summary="Planning",
        start="2026-12-12T10:00:00Z",
        end="2026-12-12T11:00:00Z",
        description="Weekly planning",
        location="Room 1",
    )

    assert result["id"] == "event-1"
    assert result["html_link"] == "https://calendar.example/event-1"
    method, url, headers, params, body, timeout = requests[0]
    assert method == "POST"
    assert url == "https://www.googleapis.com/calendar/v3/calendars/work/events"
    assert headers["Authorization"] == "Bearer calendar-access"
    assert params is None
    assert body == {
        "summary": "Planning",
        "start": {"dateTime": "2026-12-12T10:00:00Z"},
        "end": {"dateTime": "2026-12-12T11:00:00Z"},
        "description": "Weekly planning",
        "location": "Room 1",
    }
    assert timeout == 10


def test_create_event_reaction_uses_execution_context_access_token(monkeypatch):
    calls = []

    def fake_create_event(
        access_token,
        *,
        calendar_id,
        summary,
        start,
        end,
        description,
        location,
    ):
        calls.append(
            (
                access_token,
                calendar_id,
                summary,
                start,
                end,
                description,
                location,
            )
        )
        return {
            "id": "event-1",
            "html_link": "https://calendar.example/event-1",
        }

    monkeypatch.setattr(
        "app.engine.nodes.calendar_nodes.create_event_with_access_token",
        fake_create_event,
    )

    result = asyncio.run(
        CalendarCreateEvent().execute(
            CalendarCreateEventParams(
                calendar_id="work",
                summary="Planning",
                start="2026-12-12T10:00:00Z",
                end="2026-12-12T11:00:00Z",
                description="Weekly planning",
                location="Room 1",
            ),
            ExecutionContext(access_token="calendar-access"),
        )
    )

    assert calls == [
        (
            "calendar-access",
            "work",
            "Planning",
            "2026-12-12T10:00:00Z",
            "2026-12-12T11:00:00Z",
            "Weekly planning",
            "Room 1",
        )
    ]
    assert result == {
        "event_id": "event-1",
        "html_link": "https://calendar.example/event-1",
    }


def test_event_created_action_uses_execution_context_access_token(monkeypatch):
    calls = []

    def fake_list_events(
        access_token,
        *,
        calendar_id,
        query,
        max_results,
        page_token,
    ):
        calls.append((access_token, calendar_id, query, max_results, page_token))
        return {
            "events": [
                {
                    "id": "event-1",
                    "summary": "Planning",
                    "description": "Weekly planning",
                    "location": "Room 1",
                    "html_link": "https://calendar.example/event-1",
                    "start": "2026-12-12T10:00:00Z",
                    "end": "2026-12-12T11:00:00Z",
                    "created": "2026-12-11T16:00:00Z",
                    "updated": "2026-12-11T16:01:00Z",
                }
            ]
        }

    monkeypatch.setattr(
        "app.engine.nodes.calendar_nodes.list_events_with_access_token",
        fake_list_events,
    )

    result = asyncio.run(
        CalendarEventCreated().execute(
            CalendarEventCreatedParams(calendar_id="work", query="planning"),
            ExecutionContext(access_token="calendar-access"),
        )
    )

    assert calls == [("calendar-access", "work", "planning", MAX_EVENTS, None)]
    # un événement trouvé donc une boîte, identifiée par l'id de l'événement
    assert len(result) == 1
    assert result[0].id == "event-1"
    assert result[0].outputs["summary"] == "Planning"
    assert set(result[0].outputs) == set(CalendarEventCreated.outputs)


def test_list_events_calls_google_calendar_and_extracts_event(monkeypatch):
    requests = []

    class CalendarResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "items": [
                    {
                        "id": "event-1",
                        "summary": "Planning",
                        "description": "Weekly planning",
                        "location": "Room 1",
                        "htmlLink": "https://calendar.example/event-1",
                        "start": {"dateTime": "2026-12-12T10:00:00Z"},
                        "end": {"dateTime": "2026-12-12T11:00:00Z"},
                        "created": "2026-12-11T16:00:00Z",
                        "updated": "2026-12-11T16:01:00Z",
                    }
                ],
                "nextPageToken": "next-page",
            }

    def fake_request(method, url, *, headers, params, timeout):
        requests.append((method, url, headers, params, timeout))
        return CalendarResponse()

    monkeypatch.setattr(
        "app.connectors.calendar.get_valid_access_token",
        lambda *args: "calendar-access",
    )
    monkeypatch.setattr("app.connectors.calendar.httpx.request", fake_request)

    result = list_events(
        object(),
        uuid.uuid4(),
        object(),
        calendar_id="primary",
        query="planning",
        max_results=5,
        page_token="page-token",
        time_min="2026-12-11T00:00:00Z",
        updated_min="2026-12-11T15:00:00Z",
    )

    assert result == {
        "events": [
            {
                "id": "event-1",
                "summary": "Planning",
                "description": "Weekly planning",
                "location": "Room 1",
                "html_link": "https://calendar.example/event-1",
                "start": "2026-12-12T10:00:00Z",
                "end": "2026-12-12T11:00:00Z",
                "created": "2026-12-11T16:00:00Z",
                "updated": "2026-12-11T16:01:00Z",
            }
        ],
        "next_page_token": "next-page",
    }
    method, url, headers, params, timeout = requests[0]
    assert method == "GET"
    assert url == "https://www.googleapis.com/calendar/v3/calendars/primary/events"
    assert headers["Authorization"] == "Bearer calendar-access"
    assert params == {
        "maxResults": 5,
        "singleEvents": True,
        "q": "planning",
        "pageToken": "page-token",
        "timeMin": "2026-12-11T00:00:00Z",
        "updatedMin": "2026-12-11T15:00:00Z",
    }
    assert timeout == 10


def test_event_created_without_event_returns_empty_list(monkeypatch):
    """Aucun événement : liste vide"""

    def fake_list_events(access_token, *, calendar_id, query, max_results, page_token):
        return {"events": []}

    monkeypatch.setattr(
        "app.engine.nodes.calendar_nodes.list_events_with_access_token",
        fake_list_events,
    )

    result = asyncio.run(
        CalendarEventCreated().execute(
            CalendarEventCreatedParams(),
            ExecutionContext(access_token="calendar-access"),
        )
    )

    assert result == []