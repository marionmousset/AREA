from pydantic import BaseModel, Field

from app.connectors.gmail import (
    GmailAPIError,
    list_messages_with_access_token,
    send_email_with_access_token,
)
from app.engine.node import ExecutionContext, Node, NodeKind
from app.schemas.gmail import GmailSendRequest


class GmailNewEmailParams(BaseModel):
    query: str = Field(default="in:inbox", min_length=1, max_length=500)


class GmailNewEmail(Node):
    type = "gmail.newemail"
    kind = NodeKind.ACTION
    service = "gmail"
    description = "Triggers when a Gmail message matches the configured query."
    Params = GmailNewEmailParams
    outputs = ("id", "thread_id", "sender", "subject", "body")

    async def execute(
        self,
        params: BaseModel,
        context: ExecutionContext,
    ) -> dict[str, str]:
        if not isinstance(params, GmailNewEmailParams):
            raise TypeError("GmailNewEmail requires GmailNewEmailParams.")

        result = list_messages_with_access_token(
            context.access_token,
            query=params.query,
            max_results=1,
            page_token=None,
        )
        messages = result["messages"]
        if not messages:
            raise GmailAPIError(
                404,
                "gmail_no_message",
                "No Gmail message matched the query.",
            )

        message = messages[0]
        return {
            "id": message["id"],
            "thread_id": message["thread_id"],
            "sender": message["sender"],
            "subject": message["subject"],
            "body": message["body"],
        }


class GmailSendEmailParams(GmailSendRequest):
    pass


class GmailSendEmail(Node):
    type = "gmail.send_email"
    kind = NodeKind.REACTION
    service = "gmail"
    description = "Send an email from the user's Gmail account."
    Params = GmailSendEmailParams
    outputs = ("message_id",)

    async def execute(
        self,
        params: BaseModel,
        context: ExecutionContext,
    ) -> dict[str, str]:
        if not isinstance(params, GmailSendEmailParams):
            raise TypeError("GmailSendEmail requires GmailSendEmailParams.")

        result = send_email_with_access_token(
            context.access_token,
            recipient=params.to,
            subject=params.subject,
            body=params.body,
        )
        return {"message_id": result["id"]}
