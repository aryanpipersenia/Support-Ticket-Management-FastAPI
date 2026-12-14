"""Ticket business logic: CRUD, access control and the status workflow.

This service is where the interesting rules live:
  * who may see / edit which ticket (IDOR protection),
  * which status transitions are valid,
  * when ``resolved_at`` is set or cleared.
"""

from sqlalchemy.orm import Session

from app.models.ticket import Ticket, TicketStatus
from app.models.user import User, UserRole
from app.repositories.ticket_repository import TicketRepository
from app.repositories.user_repository import UserRepository
from app.schemas.ticket import TicketCreate, TicketListQuery, TicketUpdate
from app.utils.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.utils.pagination import resolve_pagination, total_pages

# Statuses an AGENT/ADMIN may move between. CLOSED is *not* fully terminal:
# staff can reopen it, but customers cannot (see CUSTOMER_TRANSITIONS).
ALLOWED_TRANSITIONS: dict[TicketStatus, set[TicketStatus]] = {
    TicketStatus.OPEN: {
        TicketStatus.IN_PROGRESS,
        TicketStatus.WAITING_FOR_CUSTOMER,
        TicketStatus.RESOLVED,
        TicketStatus.CLOSED,
    },
    TicketStatus.IN_PROGRESS: {
        TicketStatus.OPEN,
        TicketStatus.WAITING_FOR_CUSTOMER,
        TicketStatus.RESOLVED,
        TicketStatus.CLOSED,
    },
    TicketStatus.WAITING_FOR_CUSTOMER: {
        TicketStatus.IN_PROGRESS,
        TicketStatus.RESOLVED,
        TicketStatus.CLOSED,
    },
    TicketStatus.RESOLVED: {
        TicketStatus.CLOSED,
        TicketStatus.IN_PROGRESS,
        TicketStatus.OPEN,
    },
    TicketStatus.CLOSED: {TicketStatus.OPEN, TicketStatus.IN_PROGRESS},
}

# Customers can only acknowledge a resolved ticket by closing it. They can
# never reopen a CLOSED ticket.
CUSTOMER_TRANSITIONS: dict[TicketStatus, set[TicketStatus]] = {
    TicketStatus.RESOLVED: {TicketStatus.CLOSED},
}

# Fields an agent (assignee) is allowed to edit via PATCH /tickets/{id}.
AGENT_EDITABLE_FIELDS = {"priority", "category"}


class TicketService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tickets = TicketRepository(db)
        self.users = UserRepository(db)

    # --- Access helpers ----------------------------------------------------
    @staticmethod
    def can_access(ticket: Ticket, user: User) -> bool:
        """True if ``user`` is allowed to read/comment on ``ticket``."""
        if user.role == UserRole.ADMIN:
            return True
        if user.role == UserRole.AGENT:
            return ticket.assigned_agent_id == user.id
        return ticket.customer_id == user.id

    def _get_or_404(self, ticket_id: int, *, with_relations: bool = False) -> Ticket:
        ticket = self.tickets.get_by_id(ticket_id, with_relations=with_relations)
        if ticket is None:
            raise NotFoundError("Ticket not found")
        return ticket

    def get_ticket(self, ticket_id: int, *, user: User) -> Ticket:
        ticket = self._get_or_404(ticket_id, with_relations=True)
        if not self.can_access(ticket, user):
            raise ForbiddenError("You do not have access to this ticket")
        return ticket

    # --- Create / read -----------------------------------------------------
    def create_ticket(self, payload: TicketCreate, *, customer: User) -> Ticket:
        ticket = self.tickets.create(
            title=payload.title.strip(),
            description=payload.description.strip(),
            category=payload.category,
            priority=payload.priority,
            customer_id=customer.id,
        )
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def list_tickets(
        self,
        query: TicketListQuery,
        *,
        user: User,
        page: int,
        size: int,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
    ) -> tuple[list[Ticket], int, int, int]:
        filters: dict = {
            "status": query.status,
            "priority": query.priority,
            "category": query.category,
            "assigned_agent_id": query.assigned_agent_id,
            "customer_id": query.customer_id,
            "search": query.search,
        }

        # Server-side scoping: never trust the client to limit its own view.
        if user.role == UserRole.CUSTOMER:
            filters["customer_id"] = user.id
            filters["assigned_agent_id"] = None
        elif user.role == UserRole.AGENT:
            filters["assigned_agent_id"] = user.id
            filters["customer_id"] = None

        offset, limit = resolve_pagination(page, size)
        items = self.tickets.list_tickets(
            **filters, sort_by=sort_by, sort_dir=sort_dir, offset=offset, limit=limit
        )
        total = self.tickets.count_tickets(**filters)
        return items, total, max(page, 1), total_pages(total, limit)

    # --- Update ------------------------------------------------------------
    def update_ticket(self, ticket_id: int, payload: TicketUpdate, *, user: User) -> Ticket:
        ticket = self._get_or_404(ticket_id)
        if not self.can_access(ticket, user):
            raise ForbiddenError("You do not have access to this ticket")

        # ``exclude_unset`` gives us a true partial update; None values are
        # ignored to protect NOT NULL columns.
        updates = {
            field: value
            for field, value in payload.model_dump(exclude_unset=True).items()
            if value is not None
        }

        if user.role == UserRole.AGENT:
            forbidden = set(updates) - AGENT_EDITABLE_FIELDS
            if forbidden:
                raise ForbiddenError(
                    "Agents may only change ticket priority and category"
                )
        elif user.role == UserRole.CUSTOMER and ticket.status != TicketStatus.OPEN:
            raise ForbiddenError("You can only edit a ticket while it is OPEN")

        for field, value in updates.items():
            setattr(ticket, field, value)

        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def change_status(
        self, ticket_id: int, new_status: TicketStatus, *, user: User
    ) -> Ticket:
        ticket = self._get_or_404(ticket_id)
        if not self.can_access(ticket, user):
            raise ForbiddenError("You do not have access to this ticket")

        current = ticket.status
        if current == new_status:
            return ticket  # idempotent no-op

        self._validate_transition(current, new_status, user)

        self.tickets.mark_status(ticket, new_status)
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    @staticmethod
    def _validate_transition(current: TicketStatus, new_status: TicketStatus, user: User) -> None:
        if user.role == UserRole.ADMIN:
            return  # administrators may set any status
        if user.role == UserRole.AGENT:
            allowed = ALLOWED_TRANSITIONS.get(current, set())
            if new_status not in allowed:
                raise BadRequestError(
                    f"Invalid status transition: {current.value} -> {new_status.value}"
                )
            return
        # Customer
        allowed = CUSTOMER_TRANSITIONS.get(current, set())
        if new_status not in allowed:
            raise ForbiddenError(
                f"As a customer you may not change the status from {current.value} to {new_status.value}"
            )

    # --- Assignment (admins only) -----------------------------------------
    def assign_ticket(self, ticket_id: int, agent_id: int | None, *, admin: User) -> Ticket:
        ticket = self._get_or_404(ticket_id)

        if agent_id is None:
            ticket.assigned_agent_id = None
            self.db.commit()
            return self.tickets.get_by_id(ticket.id, with_relations=True)

        agent = self.users.get_by_id(agent_id)
        if agent is None:
            raise NotFoundError("Agent not found")
        if agent.role != UserRole.AGENT:
            raise BadRequestError("Tickets can only be assigned to users with the AGENT role")
        if not agent.is_active:
            raise BadRequestError("Cannot assign a ticket to an inactive agent")

        ticket.assigned_agent_id = agent.id
        self.db.commit()
        return self.tickets.get_by_id(ticket.id, with_relations=True)

    # --- Delete ------------------------------------------------------------
    def delete_ticket(self, ticket_id: int, *, user: User) -> None:
        ticket = self._get_or_404(ticket_id)

        if user.role == UserRole.ADMIN:
            pass
        elif user.role == UserRole.CUSTOMER and ticket.customer_id == user.id:
            if ticket.status not in (TicketStatus.OPEN, TicketStatus.CLOSED):
                raise ForbiddenError(
                    "You can only delete your own ticket while it is OPEN or CLOSED"
                )
        else:
            raise ForbiddenError("You are not allowed to delete this ticket")

        self.db.delete(ticket)
        self.db.commit()
