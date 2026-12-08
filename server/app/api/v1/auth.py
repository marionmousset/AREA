from fastapi import APIRouter

from app.core.errors import AppError
from app.schemas.errors import error_responses

router = APIRouter(prefix="/auth", tags=["auth"], responses=error_responses(401, 403))

@router.get("/{auth_id}", responses=error_responses(404))
async def get_auth(auth_id: int): raise AppError(404, "auth_not_found", f"auth {auth_id} does not exist.")
