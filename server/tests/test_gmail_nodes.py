import asyncio

from app.connectors.gmail_nodes import (
    GmailNewEmail,
    GmailNewEmailParams,
    GmailSendEmail,
    GmailSendEmailParams,
)
from app.engine.node import ExecutionContext


def test_gmail_new_email_action_uses_execution_context_access_token(monkeypatch):
    calls = []

    def fake_list_messages(access_token, *, query, max_results, page_token):
        calls.append((access_token, query, max_results, page_token))
        return {
            "messages": [
                {
                    "id": "message-1",
                    "thread_id": "thread-1",
                    "sender": "sender@example.com",
                    "subject": "New email",
                    "body": "Hello",
                }
            ]
        }

    monkeypatch.setattr(
        "app.connectors.gmail_nodes.list_messages_with_access_token",
        fake_list_messages,
    )

    result = asyncio.run(
        GmailNewEmail().execute(
            GmailNewEmailParams(query="from:sender@example.com"),
            ExecutionContext(access_token="gmail-access"),
        )
    )

    assert calls == [("gmail-access", "from:sender@example.com", 1, None)]
    assert result == {
        "id": "message-1",
        "thread_id": "thread-1",
        "sender": "sender@example.com",
        "subject": "New email",
        "body": "Hello",
    }


def test_gmail_send_email_reaction_uses_execution_context_access_token(monkeypatch):
    calls = []

    def fake_send_email(access_token, *, recipient, subject, body):
        calls.append((access_token, recipient, subject, body))
        return {"id": "message-1", "thread_id": "thread-1"}

    monkeypatch.setattr(
        "app.connectors.gmail_nodes.send_email_with_access_token",
        fake_send_email,
    )

    result = asyncio.run(
        GmailSendEmail().execute(
            GmailSendEmailParams(
                to="recipient@example.com",
                subject="Hello",
                body="Message body",
            ),
            ExecutionContext(access_token="gmail-access"),
        )
    )

    assert calls == [
        ("gmail-access", "recipient@example.com", "Hello", "Message body")
    ]
    assert result == {"message_id": "message-1"}
