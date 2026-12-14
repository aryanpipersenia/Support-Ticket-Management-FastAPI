"""User request / response schemas.

``UserRead`` deliberately omits ``hashed_password`` so a password hash can
never leak through an API response.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.user import UserRole


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserRoleUpdate(BaseModel):
    """Payload for ``PATCH /users/{id}/role`` (admins only)."""

    role: UserRole


class UserStatusUpdate(BaseModel):
    """Payload for ``PATCH /users/{id}/status`` (admins only)."""

    is_active: bool


class AgentSummary(BaseModel):
    """Compact agent representation used when listing assignable agents."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    is_active: bool


class UserQuery(BaseModel):
    """Query parameters for listing users (bound from the query string)."""

    role: UserRole | None = None
    is_active: bool | None = None
    search: str | None = Field(default=None, max_length=120, description="Match name or email")
