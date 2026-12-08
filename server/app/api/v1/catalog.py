from fastapi import APIRouter
from pydantic import BaseModel
from app.core.errors import AppError
from app.schemas.errors import error_responses

router = APIRouter(prefix="/catalog", tags=["catalog"], responses=error_responses(401, 403))

@router.get("/{catalog_id}", responses=error_responses(404))
async def get_catalog(catalog_id: int): raise AppError(404, "catalog_not_found", f"catalog {catalog_id} does not exist.")


class ActionDescriptor(BaseModel):
    id: str
    description: str
    params: dict          # JSON Schema des paramètres
    outputs: list[str]    # clés publiables : {{ trigger.subject }}


class ServiceDescriptor(BaseModel):
    id: str
    name: str
    requires_oauth: bool
    actions: list[ActionDescriptor]
    reactions: list[ActionDescriptor]


@router.get("", response_model=list[ServiceDescriptor])
async def get_catalog() -> list[ServiceDescriptor]:
    # Plus tard : construit depuis le registre des connecteurs (app/connectors),
    # jamais écrit en dur ici, sinon les clients et le serveur divergent.
    return []