import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal
from urllib.parse import urlencode

import httpx
import jwt
from jwt.exceptions import InvalidTokenError
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import OAuthProvider, Settings
from app.core.token_encryption import decrypt_token, encrypt_token
from app.models import Service, Subscription, User

logger = logging.getLogger(__name__)
OAUTH_STATE_ISSUER = "area"
OAUTH_STATE_PURPOSE = "service_oauth"
OAUTH_STATE_LIFETIME = timedelta(minutes=10)
TOKEN_REFRESH_LEEWAY = timedelta(seconds=60)
HTTP_TIMEOUT = 10
OAuthClient = Literal["web", "mobile"]


class OAuthFlowError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


class OAuthTokenResponse(BaseModel):
    access_token: str = Field(min_length=1)
    refresh_token: str | None = None
    expires_in: int | None = Field(default=None, ge=0)
    scope: str | list[str] | None = None


def _get_provider(settings: Settings, service_id: str) -> OAuthProvider:
    provider = settings.oauth_provider(service_id)
    if provider is None:
        raise OAuthFlowError(404, "oauth_not_supported", "This service does not support OAuth.")
    if not provider.client_id or not provider.client_secret.get_secret_value():
        raise OAuthFlowError(
            503, "oauth_not_configured", "OAuth is not configured for this service."
        )
    return provider


def _get_enabled_service(db: Session, service_id: str) -> Service:
    service = db.get(Service, service_id)
    if service is None:
        raise OAuthFlowError(404, "service_not_found", "Service not found.")
    if service.disabled_at is not None:
        raise OAuthFlowError(409, "service_disabled", "This service is disabled.")
    return service


def _redirect_uri(settings: Settings, provider: OAuthProvider, service_id: str) -> str:
    if provider.redirect_uri:
        return provider.redirect_uri
    return (
        f"{str(settings.public_api_url).rstrip('/')}{settings.api_v1_prefix}"
        f"/subscriptions/{service_id}/callback"
    )


def _state_token(
    user_id: uuid.UUID,
    service_id: str,
    settings: Settings,
    client: OAuthClient,
) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": str(user_id),
            "service": service_id,
            "purpose": OAUTH_STATE_PURPOSE,
            "client": client,
            "iat": now,
            "exp": now + OAUTH_STATE_LIFETIME,
            "iss": OAUTH_STATE_ISSUER,
            "jti": uuid.uuid4().hex,
        },
        settings.secret_key.get_secret_value(),
        algorithm="HS256",
    )


def authorization_url(
    db: Session,
    user: User,
    service_id: str,
    settings: Settings,
    client: OAuthClient = "mobile",
) -> str:
    _get_enabled_service(db, service_id)
    provider = _get_provider(settings, service_id)
    params = {
        "client_id": provider.client_id,
        "redirect_uri": _redirect_uri(settings, provider, service_id),
        "response_type": "code",
        "state": _state_token(user.id, service_id, settings, client),
    }
    if provider.scopes:
        params["scope"] = " ".join(provider.scopes)
    if service_id in {"calendar", "gmail"}:
        params["access_type"] = "offline"
        params["prompt"] = "consent"
    return f"{provider.authorization_url}?{urlencode(params)}"


def _state_claims(
    state: str,
    service_id: str,
    settings: Settings,
) -> tuple[uuid.UUID, OAuthClient]:
    try:
        claims = jwt.decode(
            state,
            settings.secret_key.get_secret_value(),
            algorithms=["HS256"],
            issuer=OAUTH_STATE_ISSUER,
            options={"require": ["exp", "iat", "iss", "sub", "service", "purpose", "jti"]},
        )
        if claims["purpose"] != OAUTH_STATE_PURPOSE or claims["service"] != service_id:
            raise InvalidTokenError("Invalid OAuth state")
        client = claims.get("client", "mobile")
        if client not in {"web", "mobile"}:
            raise InvalidTokenError("Invalid OAuth client")
        return uuid.UUID(claims["sub"]), client
    except (InvalidTokenError, ValueError, TypeError):
        raise OAuthFlowError(
            400, "invalid_oauth_state", "OAuth state is invalid or expired."
        ) from None


def oauth_client_from_state(
    state: str,
    service_id: str,
    settings: Settings,
) -> OAuthClient:
    _, client = _state_claims(state, service_id, settings)
    return client


def _request_token(provider: OAuthProvider, data: dict[str, str]) -> OAuthTokenResponse:
    headers = {"Accept": "application/json"}
    try:
        response = httpx.post(provider.token_url, data=data, headers=headers, timeout=HTTP_TIMEOUT)
        response.raise_for_status()
        return OAuthTokenResponse.model_validate(response.json())
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("OAuth token request failed: %s", type(exc).__name__)
        raise OAuthFlowError(
            502, "oauth_provider_error", "The OAuth provider could not complete the request."
        ) from None


def _scope_value(scope: str | list[str] | None) -> str | None:
    return " ".join(scope) if isinstance(scope, list) else scope


def complete_authorization(
    db: Session,
    service_id: str,
    code: str,
    state: str,
    settings: Settings,
) -> Subscription:
    user_id, _ = _state_claims(state, service_id, settings)
    _get_enabled_service(db, service_id)
    user = db.get(User, user_id)
    if user is None or user.disabled_at is not None:
        raise OAuthFlowError(400, "invalid_oauth_state", "OAuth state is invalid or expired.")

    provider = _get_provider(settings, service_id)
    result = _request_token(
        provider,
        {
            "grant_type": "authorization_code",
            "code": code,
            "client_id": provider.client_id,
            "client_secret": provider.client_secret.get_secret_value(),
            "redirect_uri": _redirect_uri(settings, provider, service_id),
        },
    )
    subscription = db.scalar(
        select(Subscription).where(
            Subscription.user_id == user_id,
            Subscription.service_id == service_id,
        )
    )
    if subscription is None:
        subscription = Subscription(user_id=user_id, service_id=service_id)
        db.add(subscription)
    subscription.access_token = encrypt_token(result.access_token, settings)
    if result.refresh_token:
        subscription.refresh_token = encrypt_token(result.refresh_token, settings)
    if result.expires_in is not None:
        subscription.token_expires_at = datetime.now(UTC) + timedelta(seconds=result.expires_in)
    else:
        subscription.token_expires_at = None
    if result.scope is not None:
        subscription.scopes = _scope_value(result.scope)
    db.commit()
    return subscription


def _refresh_subscription(
    db: Session, subscription: Subscription, provider: OAuthProvider, settings: Settings
) -> str:
    if subscription.refresh_token is None:
        raise OAuthFlowError(
            401, "oauth_reauthorization_required", "Reconnect this service to continue."
        )
    refresh_token = decrypt_token(subscription.refresh_token, settings)
    result = _request_token(
        provider,
        {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": provider.client_id,
            "client_secret": provider.client_secret.get_secret_value(),
        },
    )
    subscription.access_token = encrypt_token(result.access_token, settings)
    if result.refresh_token:
        subscription.refresh_token = encrypt_token(result.refresh_token, settings)
    if result.expires_in is not None:
        subscription.token_expires_at = datetime.now(UTC) + timedelta(seconds=result.expires_in)
    else:
        subscription.token_expires_at = None
    if result.scope is not None:
        subscription.scopes = _scope_value(result.scope)
    db.flush()
    return result.access_token


def get_valid_access_token(
    db: Session,
    user_id: uuid.UUID,
    service_id: str,
    settings: Settings,
) -> str:
    _get_enabled_service(db, service_id)
    subscription = db.scalar(
        select(Subscription)
        .where(
            Subscription.user_id == user_id,
            Subscription.service_id == service_id,
        )
        .with_for_update()
    )
    if subscription is None or subscription.access_token is None:
        raise OAuthFlowError(401, "service_not_connected", "Connect this service before using it.")
    provider = _get_provider(settings, service_id)
    now = datetime.now(UTC)
    expires_at = subscription.token_expires_at
    if expires_at is not None:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= now + TOKEN_REFRESH_LEEWAY:
            return _refresh_subscription(db, subscription, provider, settings)
    return decrypt_token(subscription.access_token, settings)
