from fastapi import APIRouter
from pydantic import BaseModel

from app.schemas.errors import error_responses

router = APIRouter(
    prefix="/catalog",
    tags=["catalog"],
    responses=error_responses(401, 403),
)


class ActionDescriptor(BaseModel):
    id: str
    description: str
    params: dict          # JSON Schema of the parameters
    outputs: list[str]    # publishable keys: {{ trigger.subject }}


class ServiceDescriptor(BaseModel):
    id: str
    name: str
    requires_oauth: bool
    actions: list[ActionDescriptor]
    reactions: list[ActionDescriptor]


@router.get("", response_model=list[ServiceDescriptor])
async def get_catalog() -> list[ServiceDescriptor]:
    # Later: built from the connector registry (app/connectors), never hard-coded here,
    # otherwise clients and server diverge.
    return []