"""Comment (ticket conversation) business logic."""

from sqlalchemy.orm import Session

from app.models.comment import Comment
from app.models.ticket import Ticket
from app.models.user import User
from app.repositories.comment_repository import CommentRepository
from app.repositories.ticket_repository import TicketRepository
from app.schemas.comment import CommentCreate
from app.services.ticket_service import TicketService
from app.utils.exceptions import ForbiddenError, NotFoundError
from app.utils.pagination import resolve_pagination, total_pages


class CommentService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.comments = CommentRepository(db)
        self.tickets = TicketRepository(db)

    def _accessible_ticket(self, ticket_id: int, user: User) -> Ticket:
        ticket = self.tickets.get_by_id(ticket_id)
        if ticket is None:
            raise NotFoundError("Ticket not found")
        # Reuse the exact same access rule as tickets so permissions never drift.
        if not TicketService.can_access(ticket, user):
            raise ForbiddenError("You do not have access to this ticket")
        return ticket

    def add_comment(self, ticket_id: int, payload: CommentCreate, *, user: User) -> Comment:
        ticket = self._accessible_ticket(ticket_id, user)
        comment = self.comments.create(
            ticket_id=ticket.id,
            # Author is ALWAYS the authenticated user - never a client-supplied id.
            author_id=user.id,
            content=payload.content.strip(),
        )
        self.db.commit()
        return self.comments.get_with_author(comment.id)

    def list_comments(
        self, ticket_id: int, *, user: User, page: int, size: int
    ) -> tuple[list[Comment], int, int, int]:
        self._accessible_ticket(ticket_id, user)
        offset, limit = resolve_pagination(page, size)
        items = self.comments.list_for_ticket(ticket_id, offset=offset, limit=limit)
        total = self.comments.count_for_ticket(ticket_id)
        return items, total, max(page, 1), total_pages(total, limit)
