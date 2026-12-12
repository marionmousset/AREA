from uuid import UUID

from fastapi import APIRouter, Response, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUserDep, DbDep, RegistryDep
from app.core.errors import AppError
from app.engine.registry import NodeRegistry
from app.engine.validation import WorkflowValidationError, validate_workflow
from app.engine.workflow import WorkflowDefinition
from app.models import Workflow
from app.schemas.errors import error_responses
from app.schemas.workflow import WorkflowCreate, WorkflowPatch, WorkflowResponse

router = APIRouter(
    prefix="/workflows",
    tags=["workflows"],
    responses=error_responses(400, 401, 403, 404),
)


def _validate_definition(value: object, registry: NodeRegistry) -> WorkflowDefinition:
    try:
        definition = WorkflowDefinition.model_validate(value)
    except ValidationError as exc:
        errors = [
            {
                "field": ".".join(str(part) for part in error["loc"]),
                "message": error["msg"],
            }
            for error in exc.errors()
        ]
        raise WorkflowValidationError(errors) from None

    validate_workflow(definition, registry)
    return definition


def _get_workflow(db: Session, user_id: UUID, workflow_id: UUID) -> Workflow:
    workflow = db.scalar(
        select(Workflow).where(
            Workflow.id == workflow_id,
            Workflow.user_id == user_id,
        )
    )
    if workflow is None:
        raise AppError(
            status.HTTP_404_NOT_FOUND,
            "workflow_not_found",
            f"Workflow {workflow_id} does not exist.",
        )
    return workflow


@router.post("", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
def create_workflow(
    payload: WorkflowCreate,
    user: CurrentUserDep,
    db: DbDep,
    registry: RegistryDep,
) -> WorkflowResponse:
    definition = _validate_definition(payload.definition, registry)
    workflow = Workflow(
        user_id=user.id,
        name=payload.name,
        enabled=payload.enabled,
        definition=definition.model_dump(mode="json", by_alias=True),
    )
    db.add(workflow)
    db.commit()
    return WorkflowResponse.model_validate(workflow)


@router.get("", response_model=list[WorkflowResponse])
def list_workflows(user: CurrentUserDep, db: DbDep) -> list[WorkflowResponse]:
    workflows = db.scalars(
        select(Workflow)
        .where(Workflow.user_id == user.id)
        .order_by(Workflow.created_at.desc())
    ).all()
    return [WorkflowResponse.model_validate(workflow) for workflow in workflows]


@router.get("/{workflow_id}", response_model=WorkflowResponse)
def get_workflow(
    workflow_id: UUID,
    user: CurrentUserDep,
    db: DbDep,
) -> WorkflowResponse:
    workflow = _get_workflow(db, user.id, workflow_id)
    return WorkflowResponse.model_validate(workflow)


@router.patch("/{workflow_id}", response_model=WorkflowResponse)
def patch_workflow(
    workflow_id: UUID,
    payload: WorkflowPatch,
    user: CurrentUserDep,
    db: DbDep,
    registry: RegistryDep,
) -> WorkflowResponse:
    workflow = _get_workflow(db, user.id, workflow_id)

    if "name" in payload.model_fields_set:
        workflow.name = payload.name
    if "enabled" in payload.model_fields_set:
        workflow.enabled = payload.enabled
    if "definition" in payload.model_fields_set:
        definition = _validate_definition(payload.definition, registry)
        workflow.definition = definition.model_dump(mode="json", by_alias=True)

    db.commit()
    return WorkflowResponse.model_validate(workflow)


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workflow(
    workflow_id: UUID,
    user: CurrentUserDep,
    db: DbDep,
) -> Response:
    workflow = _get_workflow(db, user.id, workflow_id)
    db.delete(workflow)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
