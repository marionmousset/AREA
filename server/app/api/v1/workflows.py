from fastapi import APIRouter

from app.core.errors import AppError
from app.schemas.errors import error_responses

router = APIRouter(prefix="/workflows", tags=["workflows"], responses=error_responses(401, 403))

@router.get("/{workflow_id}", responses=error_responses(404))
async def get_workflow(workflow_id: int): raise AppError(404, "workflow_not_found", f"Workflow {workflow_id} does not exist.")