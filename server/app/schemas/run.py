from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.run import RunStatus


class RunResponse(BaseModel):
    id: UUID
    workflow_id: UUID
    status: RunStatus
    node_results: list[dict[str, Any]]
    error: str | None
    started_at: datetime
    finished_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
