from datetime import datetime

from pydantic import BaseModel


class SubscriptionStatus(BaseModel):
    service_id: str
    connected: bool
    scopes: str | None = None
    token_expires_at: datetime | None = None
