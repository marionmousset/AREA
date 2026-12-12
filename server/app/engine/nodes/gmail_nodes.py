from pydantic import BaseModel, Field

from app.connectors.gmail import (
    list_messages_with_access_token,
    send_email_with_access_token,
)
from app.engine.node import ExecutionContext, Node, NodeKind, TriggerEvent
from app.schemas.gmail import GmailSendRequest

MAX_MESSAGES = 10


class GmailNewEmailParams(BaseModel):
    query: str = Field(default="in:inbox", min_length=1, max_length=500)


class GmailNewEmail(Node):
    type = "gmail.newemail"
    kind = NodeKind.ACTION
    service = "gmail"
    description = "Triggers when a Gmail message matches the configured query."
    Params = GmailNewEmailParams
    outputs = ("id", "thread_id", "sender", "subject", "body")
    initial_poll_marks_seen = True

    async def execute(
        self,
        params: BaseModel,
        context: ExecutionContext,
    ) -> list[TriggerEvent]:
        if not isinstance(params, GmailNewEmailParams):
            raise TypeError("GmailNewEmail requires GmailNewEmailParams.")

        result = list_messages_with_access_token(
            context.access_token,
            query=params.query,
            max_results=MAX_MESSAGES,
            page_token=None,
        )

        # une boîte par mail trouvé
        # aucun mail donc la boucle ne tourne pas donc []
        events = []
        for message in result["messages"]:
            events.append(
                TriggerEvent(
                    # id du mail chez Gmail : le même mail ne lancera jamais deux runs
                    id=message["id"],
                    # valeurs publiées pour les nodes suivants, clés = outputs de l'action
                    outputs={
                        "id": message["id"],
                        "thread_id": message["thread_id"],
                        "sender": message["sender"],
                        "subject": message["subject"],
                        "body": message["body"],
                    },
                )
            )

        return events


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
