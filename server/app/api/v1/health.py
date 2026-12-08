from fastapi import APIRouter
from pydantic import BaseModel

from app.core.errors import AppError
from app.schemas.errors import error_responses

router = APIRouter(prefix="/health", tags=["health"], responses=error_responses(401, 403))

@router.get("/{health_id}", responses=error_responses(404))
async def get_health(health_id: int): raise AppError(404, "health_not_found", f"health {health_id} does not exist.")

class HealthResponse(BaseModel):
    status: str = "ok"


@router.get("", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse()