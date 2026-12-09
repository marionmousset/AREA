import uuid
from datetime import UTC, datetime, timedelta

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import Settings

password_hash = PasswordHash.recommended()
JWT_ISSUER = "area"
EMAIL_CONFIRMATION_PURPOSE = "email_confirmation"


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_access_token(subject: uuid.UUID, settings: Settings) -> tuple[str, datetime]:
    issued_at = datetime.now(UTC)
    expires_at = issued_at + timedelta(minutes=settings.access_token_expire_minutes)
    token = jwt.encode(
        {
            "sub": str(subject),
            "iat": issued_at,
            "exp": expires_at,
            "iss": JWT_ISSUER,
        },
        settings.secret_key.get_secret_value(),
        algorithm="HS256",
    )
    return token, expires_at


def decode_access_token(token: str, settings: Settings) -> uuid.UUID:
    claims = jwt.decode(
        token,
        settings.secret_key.get_secret_value(),
        algorithms=["HS256"],
        issuer=JWT_ISSUER,
        options={"require": ["exp", "iat", "iss", "sub"]},
    )
    try:
        return uuid.UUID(claims["sub"])
    except (ValueError, TypeError) as exc:
        raise InvalidTokenError("Invalid subject") from exc


def create_email_confirmation_token(user_id: uuid.UUID, settings: Settings) -> str:
    issued_at = datetime.now(UTC)
    expires_at = issued_at + timedelta(hours=24)
    return jwt.encode(
        {
            "sub": str(user_id),
            "purpose": EMAIL_CONFIRMATION_PURPOSE,
            "iat": issued_at,
            "exp": expires_at,
            "iss": JWT_ISSUER,
        },
        settings.secret_key.get_secret_value(),
        algorithm="HS256",
    )


def decode_email_confirmation_token(token: str, settings: Settings) -> uuid.UUID:
    claims = jwt.decode(
        token,
        settings.secret_key.get_secret_value(),
        algorithms=["HS256"],
        issuer=JWT_ISSUER,
        options={"require": ["exp", "iat", "iss", "sub", "purpose"]},
    )
    if claims["purpose"] != EMAIL_CONFIRMATION_PURPOSE:
        raise InvalidTokenError("Invalid token purpose")
    try:
        return uuid.UUID(claims["sub"])
    except (ValueError, TypeError) as exc:
        raise InvalidTokenError("Invalid subject") from exc
