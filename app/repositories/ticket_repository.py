"""Database access for the ``tickets`` table."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Select, case, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.ticket import Ticket, TicketCategory, TicketPriority, TicketStatus
from app.models.user import User, UserRole

# Human-meaningful ordering for the "priority" sort option: a plain alphabetical
# sort would place HIGH before LOW before MEDIUM before URGENT, which is wrong.
_PRIORITY_RANK = case(
    (Ticket.priority == TicketPriority.URGENT, 4),
    (Ticket.priority == TicketPriority.HIGH, 3),
    (Ticket.priority == TicketPriority.MEDIUM, 2),
    (Ticket.priority == TicketPriority.LOW, 1),
    else_=0,
)

SORTABLE_COLUMNS: dict[str, Any] = {
    "created_at": Ticket.created_at,
    "updated_at": Ticket.updated_at,
    "priority": _PRIORITY_RANK,
    "status": Ticket.status,
    "id": Ticket.id,
}


class TicketRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --- Reads -------------------------------------------------------------
    def get_by_id(self, ticket_id: int, *, with_relations: bool = False) -> Ticket | None:
        if not with_relations:
            return self.db.get(Ticket, ticket_id)
        stmt = (
            select(Ticket)
            .options(joinedload(Ticket.customer), joinedload(Ticket.assignee))
            .where(Ticket.id == ticket_id)
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def list_tickets(
        self,
        *,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
        offset: int = 0,
        limit: int = 20,
        **filters: Any,
    ) -> list[Ticket]:
        column = SORTABLE_COLUMNS.get(sort_by, Ticket.created_at)
        order = column.desc() if sort_dir == "desc" else column.asc()
        stmt = self._filtered(select(Ticket), **filters)
        stmt = (
            stmt.options(joinedload(Ticket.customer), joinedload(Ticket.assignee))
            .order_by(order, Ticket.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self.db.execute(stmt).unique().scalars().all())

    def count_tickets(self, **filters: Any) -> int:
        stmt = self._filtered(select(func.count()).select_from(Ticket), **filters)
        return int(self.db.execute(stmt).scalar_one())

    def count_grouped(
        self,
        column: Any,
        enum_cls: type,
        **filters: Any,
    ) -> dict[str, int]:
        """Return ``{enum_value: count}`` for every member of ``enum_cls``.

        Missing values default to 0 so dashboards always expose a stable shape.
        """
        stmt = self._filtered(
            select(column, func.count()).select_from(Ticket), **filters
        ).group_by(column)
        counts = {member.value: 0 for member in enum_cls}
        for value, count in self.db.execute(stmt).all():
            if value is None:
                continue
            key = value.value if hasattr(value, "value") else str(value)
            if key in counts:
                counts[key] = int(count)
        return counts

    def list_recent(
        self,
        *,
        order_by: str = "created_at",
        limit: int = 5,
        **filters: Any,
    ) -> list[Ticket]:
        column = SORTABLE_COLUMNS.get(order_by, Ticket.created_at)
        stmt = self._filtered(select(Ticket), **filters)
        stmt = (
            stmt.options(joinedload(Ticket.customer), joinedload(Ticket.assignee))
            .order_by(column.desc(), Ticket.id.desc())
            .limit(limit)
        )
        return list(self.db.execute(stmt).unique().scalars().all())

    def workload_rows(self) -> list[tuple[int, str, str, TicketStatus | None, int]]:
        """Per-agent, per-status ticket counts.

        Returns rows of ``(agent_id, full_name, email, status, count)``. Rows
        with ``status=None`` represent agents that currently have no tickets.
        """
        stmt = (
            select(
                User.id,
                User.full_name,
                User.email,
                Ticket.status,
                func.count(Ticket.id),
            )
            .select_from(User)
            .join(Ticket, Ticket.assigned_agent_id == User.id, isouter=True)
            .where(User.role == UserRole.AGENT)
            .group_by(User.id, User.full_name, User.email, Ticket.status)
            .order_by(User.full_name)
        )
        return [tuple(row) for row in self.db.execute(stmt).all()]

    # --- Writes ------------------------------------------------------------
    def create(
        self,
        *,
        title: str,
        description: str,
        category: TicketCategory,
        priority: TicketPriority,
        customer_id: int,
    ) -> Ticket:
        ticket = Ticket(
            title=title,
            description=description,
            category=category,
            priority=priority,
            status=TicketStatus.OPEN,
            customer_id=customer_id,
        )
        self.db.add(ticket)
        self.db.flush()
        self.db.refresh(ticket)
        return ticket

    def mark_status(self, ticket: Ticket, status: TicketStatus) -> None:
        """Apply a status change and keep ``resolved_at`` consistent."""
        ticket.status = status
        if status == TicketStatus.RESOLVED:
            ticket.resolved_at = datetime.now(timezone.utc)
        elif status in (TicketStatus.OPEN, TicketStatus.IN_PROGRESS):
            # Reopened / back to work -> no longer considered resolved.
            ticket.resolved_at = None

    # --- Internals ---------------------------------------------------------
    @staticmethod
    def _filtered(
        stmt: Select,
        *,
        status: TicketStatus | None = None,
        priority: TicketPriority | None = None,
        category: TicketCategory | None = None,
        assigned_agent_id: int | None = None,
        customer_id: int | None = None,
        search: str | None = None,
    ) -> Select:
        if status is not None:
            stmt = stmt.where(Ticket.status == status)
        if priority is not None:
            stmt = stmt.where(Ticket.priority == priority)
        if category is not None:
            stmt = stmt.where(Ticket.category == category)
        if assigned_agent_id is not None:
            stmt = stmt.where(Ticket.assigned_agent_id == assigned_agent_id)
        if customer_id is not None:
            stmt = stmt.where(Ticket.customer_id == customer_id)
        if search:
            pattern = f"%{search.strip().lower()}%"
            stmt = stmt.where(
                or_(
                    func.lower(Ticket.title).like(pattern),
                    func.lower(Ticket.description).like(pattern),
                )
            )
        return stmt
