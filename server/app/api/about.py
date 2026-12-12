from fastapi import APIRouter

from app.api.deps import RegistryDep, SettingsDep
from app.core.config import Settings
from app.engine.node import NodeKind
from app.engine.registry import NodeRegistry
from app.schemas.about import About, NodeDescription, ServiceDescription


def build_about(registry: NodeRegistry, settings: Settings) -> About:
    services: dict[str, ServiceDescription] = {}
    for node in registry.all():
        service = services.setdefault(
            node.service, ServiceDescription(id=node.service,
                oauth=settings.oauth_provider(node.service) is not None, actions=[], reactions=[])
        )
        description = NodeDescription(
            type=node.type,
            description=node.description,
            params=node.Params.model_json_schema(),
            outputs=list(node.outputs),
        )
        if node.kind is NodeKind.ACTION:
            service.actions.append(description)
        else:
            service.reactions.append(description)
    return About(services=sorted(services.values(), key=lambda s: s.id))


router = APIRouter(tags=["about"])


@router.get("/about.json", response_model=About)
async def get_about(registry: RegistryDep, settings: SettingsDep) -> About:
    return build_about(registry, settings)
