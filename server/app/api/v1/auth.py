from http import HTTPStatus

from fastapi import APIRouter, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUserDep, DbDep, SettingsDep
from app.core.errors import AppError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.schemas.auth import LoginRequest, LoginResponse, RegisteredUser, UserRegistration
from app.schemas.errors import error_responses

SESSION_COOKIE = "area_session"

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    responses=error_responses(401, 409),
)


@router.post(
    "/register",
    response_model=RegisteredUser,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: UserRegistration, db: DbDep) -> RegisteredUser:
    user = User(
        username=payload.username,
        email=str(payload.email),
        password_hash=hash_password(payload.password),
    )
    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing_account = db.scalar(
            select(User.id).where(
                (User.username == payload.username) | (User.email == str(payload.email))
            )
        )
        if existing_account is not None:
            raise AppError(
                HTTPStatus.CONFLICT,
                "account_already_exists",
                "An account with this username or email already exists.",
            ) from None
        raise

    db.refresh(user)
    return RegisteredUser.model_validate(user)


@router.post(
    "/login",
    response_model=LoginResponse,
    response_model_exclude_none=True,
)
def login(
    payload: LoginRequest,
    response: Response,
    db: DbDep,
    settings: SettingsDep,
) -> LoginResponse:
    user = db.scalar(
        select(User).where(
            or_(
                func.lower(User.email) == payload.identifier,
                func.lower(User.username) == payload.identifier,
            )
        )
    )
    if (
        user is None
        or user.disabled_at is not None
        or user.password_hash is None
        or not verify_password(payload.password, user.password_hash)
    ):
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "invalid_credentials",
            "Invalid username/email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token, expires_at = create_access_token(user.id, settings)
    result = LoginResponse(user=RegisteredUser.model_validate(user))
    if payload.client == "web":
        response.set_cookie(
            key=SESSION_COOKIE,
            value=token,
            max_age=settings.access_token_expire_minutes * 60,
            expires=expires_at,
            httponly=True,
            secure=settings.environment == "prod",
            samesite="lax",
            path=settings.api_v1_prefix,
        )
        return result

    return result.model_copy(
        update={
            "access_token": token,
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,
        }
    )


@router.get("/me", response_model=RegisteredUser, responses=error_responses(401))
def get_session_user(user: CurrentUserDep) -> RegisteredUser:
    return RegisteredUser.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, settings: SettingsDep) -> Response:
    response.delete_cookie(
        key=SESSION_COOKIE,
        httponly=True,
        secure=settings.environment == "prod",
        samesite="lax",
        path=settings.api_v1_prefix,
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
