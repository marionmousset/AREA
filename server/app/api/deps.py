from typing import Annotated

from fastapi import Cookie, Depends, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.engine.registry import NodeRegistry
from app.models import Role, User

SettingsDep = Annotated[Settings, Depends(get_settings)]
DbDep = Annotated[Session, Depends(get_db)]
BearerDep = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(HTTPBearer(auto_error=False)),
]
SessionCookieDep = Annotated[str | None, Cookie(alias="area_session")]


def get_current_user(
    db: DbDep,
    settings: SettingsDep,
    bearer: BearerDep,
    session_cookie: SessionCookieDep = None,
) -> User:
    token = bearer.credentials if bearer else session_cookie
    if token is None:
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "authentication_required",
            "Authentication is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_id = decode_access_token(token, settings)
    except InvalidTokenError:
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "invalid_credentials",
            "Invalid or expired credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    user = db.scalar(select(User).where(User.id == user_id, User.disabled_at.is_(None)))
    if user is None:
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "invalid_credentials",
            "Invalid or expired credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def get_registry(request: Request) -> NodeRegistry:
    return request.app.state.registry


RegistryDep = Annotated[NodeRegistry, Depends(get_registry)]


def require_admin(user: CurrentUserDep) -> User:
    if user.role != Role.ADMIN:
        raise AppError(403, "admin_required", "Admin access is required.")
    return user


AdminDep = Annotated[User, Depends(require_admin)]
