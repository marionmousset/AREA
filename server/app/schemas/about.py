from typing import Any

from pydantic import BaseModel

ABOUT_SCHEMA_VERSION = 1


class NodeDescription(BaseModel):
    type: str
    description: str
    params: dict[str, Any]
    outputs: list[str]


class ServiceDescription(BaseModel):
    id: str
    oauth: bool
    actions: list[NodeDescription]
    reactions: list[NodeDescription]


class About(BaseModel):
    schema_version: int = ABOUT_SCHEMA_VERSION
    services: list[ServiceDescription]
