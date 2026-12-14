"""User administration endpoints (mostly admin-only)."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user, require_roles
from app.database.session import get_db
from app.models.user import User, UserRole
from app.schemas.common import Page
from app.schemas.user import (
    AgentSummary,
    UserQuery,
    UserRead,
    UserRoleUpdate,
    UserStatusUpdate,
)
from app.services.user_service import UserService
from app.utils.exceptions import ForbiddenError

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "",
    response_model=Page[UserRead],
    summary="List users with filtering and pagination (admin only)",
)
def list_users(
    role: UserRole | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    search: str | None = Query(default=None, max_length=120, description="Match name or email"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Page[UserRead]:
    query = UserQuery(role=role, is_active=is_active, search=search)
    items, total, current_page, pages = UserService(db).list_users(query, page=page, size=size)
    return Page[UserRead](
        items=[UserRead.model_validate(u) for u in items],
        total=total,
        page=current_page,
        size=size,
        pages=pages,
    )


@router.get(
    "/agents",
    response_model=list[AgentSummary],
    summary="List available agents for ticket assignment (admin only)",
)
def list_agents(
    only_active: bool = Query(default=True),
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[User]:
    return UserService(db).list_agents(only_active=only_active)


@router.get(
    "/{user_id}",
    response_model=UserRead,
    summary="Get a user by id (admin, or the user themselves)",
)
def get_user(
    user_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> User:
    if current_user.role != UserRole.ADMIN and current_user.id != user_id:
        raise ForbiddenError("You can only view your own profile")
    return UserService(db).get_user(user_id)


@router.patch(
    "/{user_id}/role",
    response_model=UserRead,
    summary="Change a user's role (admin only)",
)
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> User:
    return UserService(db).change_role(user_id, payload.role, acting_admin=current_user)


@router.patch(
    "/{user_id}/status",
    response_model=UserRead,
    summary="Activate or deactivate a user account (admin only)",
)
def update_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> User:
    return UserService(db).change_status(user_id, payload.is_active, acting_admin=current_user)
