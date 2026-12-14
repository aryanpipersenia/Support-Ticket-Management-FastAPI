"""Import all models so SQLAlchemy's registry and Alembic can see them.

Alembic's ``env.py`` imports this package to populate ``Base.metadata`` with
every table before autogenerating a migration.
"""

from app.models.comment import Comment
from app.models.ticket import Ticket, TicketCategory, TicketPriority, TicketStatus
from app.models.user import User, UserRole

__all__ = [
    "User",
    "UserRole",
    "Ticket",
    "TicketCategory",
    "TicketPriority",
    "TicketStatus",
    "Comment",
]
