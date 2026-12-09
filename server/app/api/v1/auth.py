from http import HTTPStatus

from fastapi import APIRouter, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import DbDep
from app.core.errors import AppError
from app.core.security import hash_password
from app.models import User
from app.schemas.auth import RegisteredUser, UserRegistration
from app.schemas.errors import error_responses

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    responses=error_responses(409),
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
