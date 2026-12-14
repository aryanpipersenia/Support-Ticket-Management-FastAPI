"""Database access for the ``users`` table.

Repositories contain *only* data-access logic (queries and persistence).
They never commit - transaction boundaries belong to the service layer.
"""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.user import User, UserRole


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --- Reads -------------------------------------------------------------
    def get_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        """Case-insensitive lookup by e-mail."""
        stmt = select(User).where(func.lower(User.email) == email.lower())
        return self.db.execute(stmt).scalar_one_or_none()

    def list_users(
        self,
        *,
        role: UserRole | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> list[User]:
        stmt = self._filtered(select(User), role=role, is_active=is_active, search=search)
        stmt = stmt.order_by(User.id).offset(offset).limit(limit)
        return list(self.db.execute(stmt).scalars().all())

    def count_users(
        self,
        *,
        role: UserRole | None = None,
        is_active: bool | None = None,
        search: str | None = None,
    ) -> int:
        stmt = self._filtered(select(func.count()).select_from(User), role=role, is_active=is_active, search=search)
        return int(self.db.execute(stmt).scalar_one())

    def list_agents(self, *, only_active: bool = True) -> list[User]:
        """Agents that can be assigned tickets, ordered by name."""
        stmt = select(User).where(User.role == UserRole.AGENT)
        if only_active:
            stmt = stmt.where(User.is_active.is_(True))
        return list(self.db.execute(stmt.order_by(User.full_name)).scalars().all())

    def count_by_role(self, role: UserRole) -> int:
        stmt = select(func.count()).select_from(User).where(User.role == role)
        return int(self.db.execute(stmt).scalar_one())

    # --- Writes ------------------------------------------------------------
    def create(
        self,
        *,
        full_name: str,
        email: str,
        hashed_password: str,
        role: UserRole = UserRole.CUSTOMER,
    ) -> User:
        user = User(
            full_name=full_name,
            email=email,
            hashed_password=hashed_password,
            role=role,
        )
        self.db.add(user)
        self.db.flush()  # assign PK within the current transaction
        self.db.refresh(user)  # populate DB-generated columns (timestamps)
        return user

    # --- Internals ---------------------------------------------------------
    @staticmethod
    def _filtered(stmt, *, role, is_active, search):
        if role is not None:
            stmt = stmt.where(User.role == role)
        if is_active is not None:
            stmt = stmt.where(User.is_active.is_(is_active))
        if search:
            pattern = f"%{search.strip().lower()}%"
            stmt = stmt.where(
                or_(
                    func.lower(User.full_name).like(pattern),
                    func.lower(User.email).like(pattern),
                )
            )
        return stmt
