from typing import Annotated, Literal
from urllib.parse import urlencode

from fastapi import APIRouter, Query, Response, status
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import select

from app.api.deps import CurrentUserDep, DbDep, SettingsDep
from app.connectors.oauth import (
    OAuthFlowError,
    authorization_url,
    complete_authorization,
    oauth_client_from_state,
)
from app.core.errors import AppError
from app.models import Subscription
from app.schemas.errors import error_responses
from app.schemas.subscription import SubscriptionStatus

router = APIRouter(
    prefix="/subscriptions",
    tags=["subscriptions"],
    responses=error_responses(400, 401, 404, 409, 502, 503),
)


def _raise_api_error(exc: OAuthFlowError) -> None:
    raise AppError(exc.status_code, exc.code, exc.message) from None


@router.get("", response_model=list[SubscriptionStatus], responses=error_responses(401))
def list_subscriptions(user: CurrentUserDep, db: DbDep) -> list[SubscriptionStatus]:
    subscriptions = db.scalars(
        select(Subscription)
        .where(Subscription.user_id == user.id)
        .order_by(Subscription.service_id)
    ).all()
    return [
        SubscriptionStatus(
            service_id=subscription.service_id,
            connected=subscription.access_token is not None,
            scopes=subscription.scopes,
            token_expires_at=subscription.token_expires_at,
        )
        for subscription in subscriptions
    ]


@router.get(
    "/{service_id}/authorize",
    response_class=RedirectResponse,
    response_model=None,
    responses=error_responses(401, 404, 409, 503),
)
def authorize_service(
    service_id: str,
    user: CurrentUserDep,
    db: DbDep,
    settings: SettingsDep,
    format: Literal["json"] | None = None,
    client: Literal["web", "mobile"] = "mobile",
) -> RedirectResponse | JSONResponse:
    try:
        url = authorization_url(db, user, service_id, settings, client)
    except OAuthFlowError as exc:
        _raise_api_error(exc)
    if format == "json":
        return JSONResponse({"url": url})
    return RedirectResponse(url, status_code=status.HTTP_302_FOUND)


@router.get(
    "/{service_id}/callback",
    response_class=RedirectResponse,
    response_model=None,
    responses=error_responses(400, 404, 409, 502, 503),
)
def oauth_callback(
    service_id: str,
    db: DbDep,
    settings: SettingsDep,
    state: Annotated[str, Query(min_length=1)],
    code: Annotated[str | None, Query(min_length=1)] = None,
    error: str | None = None,
) -> RedirectResponse:
    if error:
        raise AppError(
            status.HTTP_400_BAD_REQUEST,
            "oauth_authorization_denied",
            "The OAuth authorization was not granted.",
        )
    if code is None:
        raise AppError(
            status.HTTP_400_BAD_REQUEST,
            "invalid_oauth_response",
            "The OAuth provider did not return an authorization code.",
        )
    try:
        subscription = complete_authorization(db, service_id, code, state, settings)
        oauth_client = oauth_client_from_state(state, service_id, settings)
    except OAuthFlowError as exc:
        _raise_api_error(exc)
    query = urlencode({"connected": subscription.service_id})
    if oauth_client == "web":
        location = f"{str(settings.web_url).rstrip('/')}/services?{query}"
    else:
        location = f"mobile://services?{query}"
    return RedirectResponse(location, status_code=status.HTTP_302_FOUND)


@router.delete(
    "/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=error_responses(401),
)
def disconnect_service(
    service_id: str,
    user: CurrentUserDep,
    db: DbDep,
) -> Response:
    subscription = db.scalar(
        select(Subscription).where(
            Subscription.user_id == user.id,
            Subscription.service_id == service_id,
        )
    )
    if subscription is not None:
        db.delete(subscription)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
