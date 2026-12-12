from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import RegistryDep, SettingsDep
from app.core.config import Settings
from app.engine.node import NodeKind
from app.engine.registry import NodeRegistry
from app.schemas.errors import error_responses

router = APIRouter(
    prefix="/catalog",
    tags=["catalog"],
    responses=error_responses(401, 403),
)


class ActionDescriptor(BaseModel):
    id: str
    description: str
    params: dict[str, Any]
    outputs: list[str]


class ServiceDescriptor(BaseModel):
    id: str
    name: str
    requires_oauth: bool
    actions: list[ActionDescriptor]
    reactions: list[ActionDescriptor]


def build_catalog(registry: NodeRegistry, settings: Settings) -> list[ServiceDescriptor]:
    services: dict[str, ServiceDescriptor] = {}

    for node in registry.all():
        service = services.setdefault(
            node.service,
            ServiceDescriptor(
                id=node.service,
                name=node.service,
                requires_oauth=settings.oauth_provider(node.service) is not None,
                actions=[],
                reactions=[],
            ),
        )
        description = ActionDescriptor(
            id=node.type,
            description=node.description,
            params=node.Params.model_json_schema(),
            outputs=list(node.outputs),
        )
        if node.kind is NodeKind.ACTION:
            service.actions.append(description)
        else:
            service.reactions.append(description)

    return sorted(services.values(), key=lambda service: service.id)


@router.get("", response_model=list[ServiceDescriptor])
async def get_catalog(
    registry: RegistryDep,
    settings: SettingsDep,
) -> list[ServiceDescriptor]:
    return build_catalog(registry, settings)
