"""Authentication request / response schemas."""

import re

from pydantic import BaseModel, EmailStr, Field, field_validator

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 72  # bcrypt only hashes the first 72 bytes


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120, examples=["Jane Customer"])
    email: EmailStr = Field(examples=["jane@example.com"])
    password: str = Field(
        min_length=MIN_PASSWORD_LENGTH,
        max_length=MAX_PASSWORD_LENGTH,
        examples=["Str0ngPass"],
        description="At least 8 characters, including a letter and a digit.",
    )

    @field_validator("full_name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("full_name must not be empty")
        return value

    @field_validator("password")
    @classmethod
    def _password_strength(cls, value: str) -> str:
        """Enforce a minimal password policy (letter + digit)."""
        if not re.search(r"[A-Za-z]", value):
            raise ValueError("password must contain at least one letter")
        if not re.search(r"\d", value):
            raise ValueError("password must contain at least one digit")
        return value


class LoginRequest(BaseModel):
    email: EmailStr = Field(examples=["jane@example.com"])
    password: str = Field(examples=["Str0ngPass"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Token lifetime in seconds")


class TokenPayload(BaseModel):
    """Decoded JWT claims."""

    sub: str
    exp: int
    iat: int
    type: str = "access"
