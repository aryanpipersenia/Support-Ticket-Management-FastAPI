"""User administration business logic (admin-facing)."""

from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserQuery
from app.utils.exceptions import BadRequestError, NotFoundError, ForbiddenError
from app.utils.pagination import resolve_pagination, total_pages


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def get_user(self, user_id: int) -> User:
        user = self.users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found")
        return user

    def list_users(
        self, query: UserQuery, *, page: int, size: int
    ) -> tuple[list[User], int, int, int]:
        offset, limit = resolve_pagination(page, size)
        items = self.users.list_users(
            role=query.role,
            is_active=query.is_active,
            search=query.search,
            offset=offset,
            limit=limit,
        )
        total = self.users.count_users(
            role=query.role, is_active=query.is_active, search=query.search
        )
        return items, total, max(page, 1), total_pages(total, limit)

    def list_agents(self, *, only_active: bool = True) -> list[User]:
        return self.users.list_agents(only_active=only_active)

    def change_role(self, user_id: int, role: UserRole, *, acting_admin: User) -> User:
        user = self.get_user(user_id)
        # Prevent an admin from accidentally locking themselves out by removing
        # their own admin role.
        if user.id == acting_admin.id and role != UserRole.ADMIN:
            raise BadRequestError("You cannot change your own admin role")
        user.role = role
        self.db.commit()
        self.db.refresh(user)
        return user

    def change_status(self, user_id: int, is_active: bool, *, acting_admin: User) -> User:
        user = self.get_user(user_id)
        if user.id == acting_admin.id and not is_active:
            raise BadRequestError("You cannot deactivate your own account")
        user.is_active = is_active
        self.db.commit()
        self.db.refresh(user)
        return user
