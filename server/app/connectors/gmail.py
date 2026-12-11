import base64
import logging
import uuid
from email.header import decode_header, make_header
from email.headerregistry import Address
from email.message import EmailMessage, Message
from email.utils import parseaddr
from typing import Any
from urllib.parse import quote

import httpx
from sqlalchemy.orm import Session

from app.connectors.oauth import get_valid_access_token
from app.core.config import Settings

logger = logging.getLogger(__name__)
GMAIL_API_URL = "https://gmail.googleapis.com/gmail/v1/users/me"
HTTP_TIMEOUT = 10


class GmailAPIError(Exception):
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
    params: dict[str, str | int] | None = None,
    body: dict[str, str] | None = None,
) -> dict[str, Any]:
    try:
        response = httpx.request(
            method,
            url,
            headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
            params=params,
            json=body,
            timeout=HTTP_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()
    except (httpx.HTTPError, ValueError):
        logger.warning("Gmail API request failed")
        raise GmailAPIError(
            502, "gmail_provider_error", "Gmail could not complete the request."
        ) from None

    if not isinstance(result, dict):
        raise GmailAPIError(502, "gmail_invalid_response", "Gmail returned an invalid response.")
    return result


def _header_value(headers: Any, name: str) -> str | None:
    if not isinstance(headers, list):
        raise GmailAPIError(502, "gmail_invalid_response", "Gmail returned an invalid response.")
    for header in headers:
        if not isinstance(header, dict) or not isinstance(header.get("name"), str):
            raise GmailAPIError(
                502, "gmail_invalid_response", "Gmail returned an invalid response."
            )
        if header["name"].lower() == name.lower():
            value = header.get("value")
            if not isinstance(value, str):
                raise GmailAPIError(
                    502, "gmail_invalid_response", "Gmail returned an invalid response."
                )
            return value
    return None


def _decode_body_part(part: dict[str, Any]) -> tuple[str, str] | None:
    mime_type = part.get("mimeType")
    body = part.get("body")
    if mime_type not in {"text/plain", "text/html"} or part.get("filename"):
        return None
    if not isinstance(body, dict) or not isinstance(body.get("data"), str):
        return None

    encoded = body["data"]
    try:
        content = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        content_type = _header_value(part.get("headers", []), "Content-Type") or mime_type
        content_type_header = Message()
        content_type_header["Content-Type"] = content_type
        charset = content_type_header.get_content_charset() or "utf-8"
        return mime_type, content.decode(charset, errors="replace")
    except (LookupError, ValueError):
        raise GmailAPIError(
            502, "gmail_invalid_response", "Gmail returned an invalid message body."
        ) from None


def _message_body(payload: dict[str, Any]) -> str:
    body_parts: list[tuple[str, str]] = []
    pending = [payload]
    while pending:
        part = pending.pop()
        if not isinstance(part, dict):
            raise GmailAPIError(
                502, "gmail_invalid_response", "Gmail returned an invalid response."
            )
        decoded = _decode_body_part(part)
        if decoded is not None:
            body_parts.append(decoded)
        children = part.get("parts", [])
        if not isinstance(children, list):
            raise GmailAPIError(
                502, "gmail_invalid_response", "Gmail returned an invalid response."
            )
        pending.extend(reversed(children))

    for preferred_type in ("text/plain", "text/html"):
        for mime_type, content in body_parts:
            if mime_type == preferred_type:
                return content
    return ""


def _get_message(access_token: str, message_id: str) -> dict[str, str]:
    result = _request_json(
        "GET",
        f"{GMAIL_API_URL}/messages/{quote(message_id, safe='')}",
        access_token,
        params={"format": "full"},
    )
    message_payload = result.get("payload")
    message_id_result = result.get("id")
    thread_id = result.get("threadId")
    if (
        not isinstance(message_payload, dict)
        or not isinstance(message_id_result, str)
        or not isinstance(thread_id, str)
    ):
        raise GmailAPIError(502, "gmail_invalid_response", "Gmail returned an invalid response.")

    headers = message_payload.get("headers")
    sender_header = _header_value(headers, "From")
    subject_header = _header_value(headers, "Subject") or ""
    if sender_header is None:
        raise GmailAPIError(
            502, "gmail_invalid_response", "Gmail returned a message without a sender."
        )
    try:
        decoded_sender = str(make_header(decode_header(sender_header)))
        subject = str(make_header(decode_header(subject_header)))
    except (LookupError, UnicodeError):
        raise GmailAPIError(
            502, "gmail_invalid_response", "Gmail returned invalid message headers."
        ) from None
    sender = parseaddr(decoded_sender)[1]
    if not sender:
        raise GmailAPIError(
            502, "gmail_invalid_response", "Gmail returned a message without a sender."
        )
    return {
        "id": message_id_result,
        "thread_id": thread_id,
        "sender": sender,
        "subject": subject,
        "body": _message_body(message_payload),
    }


def list_messages(
    db: Session,
    user_id: uuid.UUID,
    settings: Settings,
    *,
    query: str | None,
    max_results: int,
    page_token: str | None,
) -> dict[str, Any]:
    access_token = get_valid_access_token(db, user_id, "gmail", settings)
    return list_messages_with_access_token(
        access_token,
        query=query,
        max_results=max_results,
        page_token=page_token,
    )


def list_messages_with_access_token(
    access_token: str,
    *,
    query: str | None,
    max_results: int,
    page_token: str | None,
) -> dict[str, Any]:
    params: dict[str, str | int] = {"maxResults": max_results}
    if query:
        params["q"] = query
    if page_token:
        params["pageToken"] = page_token

    result = _request_json("GET", f"{GMAIL_API_URL}/messages", access_token, params=params)
    raw_messages = result.get("messages", [])
    if not isinstance(raw_messages, list) or any(
        not isinstance(message, dict)
        or not isinstance(message.get("id"), str)
        or not isinstance(message.get("threadId"), str)
        for message in raw_messages
    ):
        raise GmailAPIError(502, "gmail_invalid_response", "Gmail returned an invalid response.")

    next_page_token = result.get("nextPageToken")
    result_size_estimate = result.get("resultSizeEstimate", 0)
    if (next_page_token is not None and not isinstance(next_page_token, str)) or not isinstance(
        result_size_estimate, int
    ):
        raise GmailAPIError(502, "gmail_invalid_response", "Gmail returned an invalid response.")
    return {
        "messages": [_get_message(access_token, message["id"]) for message in raw_messages],
        "next_page_token": next_page_token,
        "result_size_estimate": result_size_estimate,
    }


def send_email(
    db: Session,
    user_id: uuid.UUID,
    settings: Settings,
    *,
    recipient: str,
    subject: str,
    body: str,
) -> dict[str, str]:
    access_token = get_valid_access_token(db, user_id, "gmail", settings)
    return send_email_with_access_token(
        access_token,
        recipient=recipient,
        subject=subject,
        body=body,
    )


def send_email_with_access_token(
    access_token: str,
    *,
    recipient: str,
    subject: str,
    body: str,
) -> dict[str, str]:
    message = EmailMessage()
    message["To"] = Address(addr_spec=recipient)
    message["Subject"] = subject
    message.set_content(body)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii").rstrip("=")

    result = _request_json(
        "POST",
        f"{GMAIL_API_URL}/messages/send",
        access_token,
        body={"raw": raw},
    )
    message_id = result.get("id")
    thread_id = result.get("threadId")
    if not isinstance(message_id, str) or not isinstance(thread_id, str):
        raise GmailAPIError(502, "gmail_invalid_response", "Gmail returned an invalid response.")
    return {"id": message_id, "thread_id": thread_id}
