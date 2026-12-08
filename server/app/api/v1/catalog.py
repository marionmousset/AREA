
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.core.errors import AppError
from app.schemas.errors import error_responses

router = APIRouter(prefix="/catalog",tags=["catalog"], responses=error_responses(401, 403),
)

class ActionDescriptor(BaseModel):
    id: str
    description: str
    params: dict[str, Any] = Field(
        default_factory=dict,
        description="JSON Schema describing the action parameters.",
    )
    outputs: list[str] = Field(
        default_factory=list,
        description="Publishable output keys, e.g. {{ trigger.subject }}.",
    )


class ServiceDescriptor(BaseModel):
    id: str
    name: str
    requires_oauth: bool
    actions: list[ActionDescriptor] = Field(default_factory=list)
    reactions: list[ActionDescriptor] = Field(default_factory=list)


@router.get(
    "",
    response_model=list[ServiceDescriptor],
    summary="Get available services",
    description="Returns all available services with their actions and reactions.",
)
async def get_catalog() -> list[ServiceDescriptor]:

    # TODO: faire the catalog from the connector registry.
    return []


@router.get("/{catalog_id}", responses=error_responses(404), summary="Get a catalog entry",
)
async def get_catalog_entry(catalog_id: int):

    raise AppError(
        404,
        "catalog_not_found",
        f"Catalog {catalog_id} does not exist.",
    )