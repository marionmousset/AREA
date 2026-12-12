from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class WorkflowCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    enabled: bool = True
    definition: dict[str, Any]


class WorkflowPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    enabled: bool | None = None
    definition: dict[str, Any] | None = None

    @model_validator(mode="after")
    def reject_null_fields(self) -> "WorkflowPatch":
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class WorkflowResponse(BaseModel):
    id: UUID
    name: str
    enabled: bool
    definition: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
