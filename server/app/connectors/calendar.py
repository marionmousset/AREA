import logging
import uuid
from typing import Any
from urllib.parse import quote

import httpx
from sqlalchemy.orm import Session

from app.connectors.oauth import get_valid_access_token
from app.core.config import Settings

logger = logging.getLogger(__name__)
CALENDAR_API_URL = "https://www.googleapis.com/calendar/v3/calendars"
HTTP_TIMEOUT = 10


class CalendarAPIError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def _request_json(
    method: str,
    url: str,
    access_token: str,
    *,
    params: dict[str, str | int | bool] | None = None,
    json: dict[str, Any] | None = None,
) -> dict[str, Any]:
    try:
        request_kwargs: dict[str, Any] = {
            "headers": {
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
            },
            "params": params,
            "timeout": HTTP_TIMEOUT,
        }
        if json is not None:
            request_kwargs["json"] = json
        response = httpx.request(method, url, **request_kwargs)
        response.raise_for_status()
        result = response.json()
    except (httpx.HTTPError, ValueError):
        logger.warning("Calendar API request failed")
        raise CalendarAPIError(
            502,
            "calendar_provider_error",
            "Calendar could not complete the request.",
        ) from None

    if not isinstance(result, dict):
        raise CalendarAPIError(
            502,
            "calendar_invalid_response",
            "Calendar returned an invalid response.",
        )
    return result


def create_event_with_access_token(
    access_token: str,
    *,
    calendar_id: str = "primary",
    summary: str,
    start: str,
    end: str,
    description: str | None = None,
    location: str | None = None,
) -> dict[str, str]:
    event: dict[str, Any] = {
        "summary": summary,
        "start": {"dateTime": start},
        "end": {"dateTime": end},
    }
    if description is not None:
        event["description"] = description
    if location is not None:
        event["location"] = location

    result = _request_json(
        "POST",
        f"{CALENDAR_API_URL}/{quote(calendar_id, safe='')}/events",
        access_token,
        json=event,
    )
    return _event_details(result)


def _optional_string(event: dict[str, Any], key: str) -> str:
    value = event.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise CalendarAPIError(
            502,
            "calendar_invalid_response",
            "Calendar returned an invalid event.",
        )
    return value


def _event_time(event: dict[str, Any], key: str) -> str:
    value = event.get(key)
    if not isinstance(value, dict):
        raise CalendarAPIError(
            502,
            "calendar_invalid_response",
            "Calendar returned an invalid event time.",
        )
    time = value.get("dateTime") or value.get("date")
    if not isinstance(time, str):
        raise CalendarAPIError(
            502,
            "calendar_invalid_response",
            "Calendar returned an invalid event time.",
        )
    return time


def _event_details(event: dict[str, Any]) -> dict[str, str]:
    event_id = event.get("id")
    if not isinstance(event_id, str):
        raise CalendarAPIError(
            502,
            "calendar_invalid_response",
            "Calendar returned an event without an id.",
        )
    return {
        "id": event_id,
        "summary": _optional_string(event, "summary"),
        "description": _optional_string(event, "description"),
        "location": _optional_string(event, "location"),
        "html_link": _optional_string(event, "htmlLink"),
        "start": _event_time(event, "start"),
        "end": _event_time(event, "end"),
        "created": _optional_string(event, "created"),
        "updated": _optional_string(event, "updated"),
    }


def list_events(
    db: Session,
    user_id: uuid.UUID,
    settings: Settings,
    *,
    calendar_id: str = "primary",
    query: str | None = None,
    max_results: int = 100,
    page_token: str | None = None,
    time_min: str | None = None,
    updated_min: str | None = None,
) -> dict[str, Any]:
    access_token = get_valid_access_token(db, user_id, "calendar", settings)
    return list_events_with_access_token(
        access_token,
        calendar_id=calendar_id,
        query=query,
        max_results=max_results,
        page_token=page_token,
        time_min=time_min,
        updated_min=updated_min,
    )


def list_events_with_access_token(
    access_token: str,
    *,
    calendar_id: str = "primary",
    query: str | None = None,
    max_results: int = 100,
    page_token: str | None = None,
    time_min: str | None = None,
    updated_min: str | None = None,
) -> dict[str, Any]:
    params: dict[str, str | int | bool] = {
        "maxResults": max_results,
        "singleEvents": True,
    }
    if query:
        params["q"] = query
    if page_token:
        params["pageToken"] = page_token
    if time_min:
        params["timeMin"] = time_min
    if updated_min:
        params["updatedMin"] = updated_min

    result = _request_json(
        "GET",
        f"{CALENDAR_API_URL}/{quote(calendar_id, safe='')}/events",
        access_token,
        params=params,
    )
    raw_events = result.get("items", [])
    if not isinstance(raw_events, list) or any(
        not isinstance(event, dict) for event in raw_events
    ):
        raise CalendarAPIError(
            502,
            "calendar_invalid_response",
            "Calendar returned an invalid response.",
        )

    next_page_token = result.get("nextPageToken")
    if next_page_token is not None and not isinstance(next_page_token, str):
        raise CalendarAPIError(
            502,
            "calendar_invalid_response",
            "Calendar returned an invalid response.",
        )
    return {
        "events": [_event_details(event) for event in raw_events],
        "next_page_token": next_page_token,
    }
