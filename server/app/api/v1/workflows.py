from fastapi import APIRouter

from app.schemas.errors import error_responses

router = APIRouter(
    prefix="/workflows",
    tags=["workflows"],
    responses=error_responses(401, 403),
)
