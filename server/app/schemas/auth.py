import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.user import Role


class UserRegistration(BaseModel):
    username: str = Field(
        min_length=3,
        max_length=32,
        pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]*$",
    )
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username", "email", mode="before")
    @classmethod
    def normalize_identifiers(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class RegisteredUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str | None
    email: str
    role: Role
    created_at: datetime


class RegistrationResponse(BaseModel):
    message: str


class ConfirmationResendRequest(BaseModel):
    email: EmailStr

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class ConfirmationResendResponse(BaseModel):
    message: str


class LoginRequest(BaseModel):
    identifier: str = Field(
        min_length=1,
        max_length=320,
        pattern=r"^[^\x00]+$",
    )
    password: str = Field(min_length=1, max_length=128)
    client: Literal["web", "mobile"]

    @field_validator("identifier", mode="before")
    @classmethod
    def normalize_identifier(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class LoginResponse(BaseModel):
    user: RegisteredUser
    access_token: str | None = None
    token_type: Literal["bearer"] | None = None
    expires_in: int | None = None


class AdminUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str | None
    email: str
    role: Role
    created_at: datetime
    email_verified_at: datetime | None
    disabled_at: datetime | None
