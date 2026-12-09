import uuid
from datetime import datetime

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
