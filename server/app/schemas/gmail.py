from email.headerregistry import Address

from pydantic import BaseModel, Field, field_validator


class GmailSendRequest(BaseModel):
    to: str = Field(min_length=3, max_length=320)
    subject: str = Field(min_length=1, max_length=998)
    body: str = Field(max_length=1_000_000)

    @field_validator("to")
    @classmethod
    def valid_recipient(cls, value: str) -> str:
        try:
            Address(addr_spec=value)
        except ValueError:
            raise ValueError("A valid recipient email address is required.") from None
        return value

    @field_validator("subject")
    @classmethod
    def valid_subject(cls, value: str) -> str:
        if "\r" in value or "\n" in value:
            raise ValueError("Subject must not contain line breaks.")
        return value


class GmailSendResponse(BaseModel):
    id: str
    thread_id: str


class GmailMessage(BaseModel):
    id: str
    thread_id: str
    sender: str
    subject: str
    body: str


class GmailMessageList(BaseModel):
    messages: list[GmailMessage]
    next_page_token: str | None = None
    result_size_estimate: int
