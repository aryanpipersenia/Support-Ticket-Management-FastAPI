"""User ORM model and the role enumeration."""

import enum
from datetime import datetime

from sqlalchemy import Boolean, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class UserRole(str, enum.Enum):
    """The three actors in the system. Stored as a plain string in the DB."""

    CUSTOMER = "CUSTOMER"
    AGENT = "AGENT"
    ADMIN = "ADMIN"


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        # native_enum=False -> stored as VARCHAR with a CHECK constraint.
        # This keeps migrations portable and avoids PostgreSQL-specific
        # ALTER TYPE migrations when the set of roles changes.
        Enum(UserRole, name="user_role", native_enum=False, length=20),
        default=UserRole.CUSTOMER,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships ---------------------------------------------------------
    # A user (customer) can create many tickets. ``foreign_keys`` is required
    # because Ticket has *two* foreign keys pointing at users.
    created_tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="customer",
        foreign_keys="Ticket.customer_id",
        cascade="all, delete-orphan",
    )
    assigned_tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="assignee",
        foreign_keys="Ticket.assigned_agent_id",
    )
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="author",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<User id={self.id} email={self.email!r} role={self.role.value}>"


# Imported for type checking of the relationship targets above. Placed at the
# bottom to avoid a circular import at module load time.
from app.models.comment import Comment  # noqa: E402
from app.models.ticket import Ticket  # noqa: E402
