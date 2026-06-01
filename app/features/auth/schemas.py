from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field, TypeAdapter, field_validator

from app.db.models.user import User

_email_adapter = TypeAdapter(EmailStr)


class CredentialsIn(BaseModel):
    email: str
    password: str = Field(min_length=8)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Email is required")

        try:
            return str(_email_adapter.validate_python(value.strip().lower()))
        except Exception as exc:
            raise ValueError("A valid email is required") from exc

    @field_validator("password", mode="before")
    @classmethod
    def validate_password(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("Password is required")
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters")
        return value


class SafeUser(BaseModel):
    id: int
    email: EmailStr


class AuthResponse(BaseModel):
    user: SafeUser
    token: str


class MeResponse(BaseModel):
    user: SafeUser


def to_safe_user(user: User) -> SafeUser:
    return SafeUser(id=user.id, email=user.email)


def to_auth_response(user: User, token: str) -> AuthResponse:
    return AuthResponse(user=to_safe_user(user), token=token)
