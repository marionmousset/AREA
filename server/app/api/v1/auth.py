import html
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Form, Response, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from jwt.exceptions import InvalidTokenError
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUserDep, DbDep, SettingsDep
from app.core.email import EmailDeliveryError, send_confirmation_email
from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    create_email_confirmation_token,
    decode_email_confirmation_token,
    hash_password,
    verify_password,
)
from app.models import User
from app.schemas.auth import (
    ConfirmationResendRequest,
    ConfirmationResendResponse,
    LoginRequest,
    LoginResponse,
    RegisteredUser,
    RegistrationResponse,
    UserRegistration,
)
from app.schemas.errors import error_responses

SESSION_COOKIE = "area_session"
CONFIRMATION_EMAIL_COOLDOWN = timedelta(minutes=1)

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    responses=error_responses(400, 401, 403, 409, 503),
)


@router.post(
    "/register",
    response_model=RegistrationResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def register(payload: UserRegistration, db: DbDep, settings: SettingsDep) -> RegistrationResponse:
    now = datetime.now(UTC)
    user = User(
        username=payload.username,
        email=str(payload.email),
        password_hash=hash_password(payload.password),
        confirmation_email_sent_at=now,
    )
    db.add(user)

    try:
        db.flush()
        token = create_email_confirmation_token(user.id, settings)
        link = (
            f"{str(settings.public_api_url).rstrip('/')}{settings.api_v1_prefix}"
            f"/auth/confirm-email?token={quote(token, safe='')}"
        )
        send_confirmation_email(settings, user.email, link)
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
    except EmailDeliveryError:
        db.rollback()
        raise AppError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "email_delivery_failed",
            "Could not send the confirmation email. Please try again.",
        ) from None

    return RegistrationResponse(message="Account created. Check your email to confirm it.")


@router.post(
    "/resend-confirmation",
    response_model=ConfirmationResendResponse,
    status_code=status.HTTP_202_ACCEPTED,
    responses=error_responses(503),
)
def resend_confirmation(
    payload: ConfirmationResendRequest,
    db: DbDep,
    settings: SettingsDep,
) -> ConfirmationResendResponse:
    response = ConfirmationResendResponse(
        message="If the account is awaiting confirmation, a new link will be sent."
    )
    user = db.scalar(select(User).where(func.lower(User.email) == str(payload.email).lower()))
    if user is None or user.email_verified_at is not None or user.disabled_at is not None:
        return response

    now = datetime.now(UTC)
    sent_at = user.confirmation_email_sent_at
    if sent_at is not None:
        if sent_at.tzinfo is None:
            sent_at = sent_at.replace(tzinfo=UTC)
        if sent_at > now - CONFIRMATION_EMAIL_COOLDOWN:
            return response

    token = create_email_confirmation_token(user.id, settings)
    link = (
        f"{str(settings.public_api_url).rstrip('/')}{settings.api_v1_prefix}"
        f"/auth/confirm-email?token={quote(token, safe='')}"
    )
    try:
        send_confirmation_email(settings, user.email, link)
    except EmailDeliveryError:
        raise AppError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "email_delivery_failed",
            "Could not send the confirmation email. Please try again.",
        ) from None

    user.confirmation_email_sent_at = now
    db.commit()
    return response


@router.get(
    "/confirm-email",
    response_class=JSONResponse,
    responses={
        200: {
            "description": "Confirmation form",
            "content": {"text/html": {"schema": {"type": "string"}}},
        }
    },
)
def show_confirmation_form(token: str, settings: SettingsDep) -> HTMLResponse:
    escaped_token = html.escape(token, quote=True)
    action = html.escape(
        f"{settings.api_v1_prefix}/auth/confirm-email",
        quote=True,
    )
    return HTMLResponse(
        content=(
            '<!doctype html><html lang="en"><meta charset="utf-8">'
            "<title>Confirm AREA account</title><h1>Confirm your email</h1>"
            f'<form method="post" action="{action}">'
            f'<input type="hidden" name="token" value="{escaped_token}">'
            '<button type="submit">Confirm account</button></form></html>'
        ),
        headers={
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": (
                "default-src 'none'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
            ),
        },
    )


@router.post(
    "/confirm-email",
    status_code=status.HTTP_303_SEE_OTHER,
    response_class=Response,
    responses=error_responses(400),
)
def confirm_email(
    token: Annotated[str, Form(min_length=1)],
    db: DbDep,
    settings: SettingsDep,
) -> RedirectResponse:
    try:
        user_id = decode_email_confirmation_token(token, settings)
    except InvalidTokenError:
        raise AppError(
            status.HTTP_400_BAD_REQUEST,
            "invalid_confirmation_link",
            "This confirmation link is invalid or has expired.",
        ) from None

    user = db.get(User, user_id)
    if user is None:
        raise AppError(
            status.HTTP_400_BAD_REQUEST,
            "invalid_confirmation_link",
            "This confirmation link is invalid or has expired.",
        )

    if user.email_verified_at is None:
        user.email_verified_at = datetime.now(UTC)
        db.commit()

    return RedirectResponse(
        url=f"{settings.api_v1_prefix}/auth/confirmation-success",
        status_code=status.HTTP_303_SEE_OTHER,
        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
    )


@router.get("/confirmation-success", response_class=HTMLResponse, include_in_schema=False)
def show_confirmation_success() -> HTMLResponse:
    return HTMLResponse(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        "<title>Account confirmed</title><h1>Email confirmed</h1>"
        "<p>You can now sign in to AREA.</p></html>"
    )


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

    if user.email_verified_at is None:
        raise AppError(
            status.HTTP_403_FORBIDDEN,
            "email_not_confirmed",
            "Confirm your email before logging in.",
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
