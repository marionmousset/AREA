from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUserDep, DbDep, SettingsDep
from app.connectors.gmail import GmailAPIError, list_messages, send_email
from app.connectors.oauth import OAuthFlowError
from app.core.errors import AppError
from app.schemas.errors import error_responses
from app.schemas.gmail import GmailMessageList, GmailSendRequest, GmailSendResponse

router = APIRouter(
    prefix="/gmail",
    tags=["gmail"],
    responses=error_responses(400, 401, 403, 404, 409, 502, 503),
)


def _raise_api_error(exc: GmailAPIError | OAuthFlowError) -> None:
    raise AppError(exc.status_code, exc.code, exc.message) from None


@router.get("/messages", response_model=GmailMessageList)
def get_messages(
    user: CurrentUserDep,
    db: DbDep,
    settings: SettingsDep,
    query: Annotated[str | None, Query(max_length=500)] = None,
    max_results: Annotated[int, Query(ge=1, le=100)] = 20,
    page_token: Annotated[str | None, Query(max_length=2000)] = None,
) -> GmailMessageList:
    try:
        result = list_messages(
            db,
            user.id,
            settings,
            query=query,
            max_results=max_results,
            page_token=page_token,
        )
        db.commit()
    except (GmailAPIError, OAuthFlowError) as exc:
        _raise_api_error(exc)
    return GmailMessageList.model_validate(result)


@router.post(
    "/messages/send",
    response_model=GmailSendResponse,
    status_code=status.HTTP_201_CREATED,
)
def send_message(
    request: GmailSendRequest,
    user: CurrentUserDep,
    db: DbDep,
    settings: SettingsDep,
) -> GmailSendResponse:
    try:
        result = send_email(
            db,
            user.id,
            settings,
            recipient=request.to,
            subject=request.subject,
            body=request.body,
        )
        db.commit()
    except (GmailAPIError, OAuthFlowError) as exc:
        _raise_api_error(exc)
    return GmailSendResponse.model_validate(result)
