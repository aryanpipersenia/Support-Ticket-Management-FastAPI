"""Dashboard / statistics business logic.

Every number here comes from a database aggregate query - nothing is
hardcoded or counted in Python from a partially-loaded result set.
"""

from sqlalchemy.orm import Session

from app.models.ticket import Ticket, TicketCategory, TicketPriority, TicketStatus
from app.models.user import User, UserRole
from app.repositories.ticket_repository import TicketRepository
from app.repositories.user_repository import UserRepository
from app.schemas.dashboard import (
    AdminDashboard,
    AgentDashboard,
    AgentWorkload,
    CustomerDashboard,
)
from app.schemas.ticket import TicketRead

RECENT_LIMIT = 5


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tickets = TicketRepository(db)
        self.users = UserRepository(db)

    # --- Admin -------------------------------------------------------------
    def admin_dashboard(self) -> AdminDashboard:
        by_status = self.tickets.count_grouped(Ticket.status, TicketStatus)
        by_priority = self.tickets.count_grouped(Ticket.priority, TicketPriority)
        by_category = self.tickets.count_grouped(Ticket.category, TicketCategory)

        return AdminDashboard(
            total_users=self.users.count_users(),
            total_customers=self.users.count_by_role(UserRole.CUSTOMER),
            total_agents=self.users.count_by_role(UserRole.AGENT),
            total_tickets=self.tickets.count_tickets(),
            open_tickets=by_status[TicketStatus.OPEN.value],
            in_progress_tickets=by_status[TicketStatus.IN_PROGRESS.value],
            waiting_tickets=by_status[TicketStatus.WAITING_FOR_CUSTOMER.value],
            resolved_tickets=by_status[TicketStatus.RESOLVED.value],
            closed_tickets=by_status[TicketStatus.CLOSED.value],
            tickets_by_status=by_status,
            tickets_by_priority=by_priority,
            tickets_by_category=by_category,
            agent_workload=self._agent_workload(),
        )

    def _agent_workload(self) -> list[AgentWorkload]:
        """Aggregate the per-agent / per-status rows into one object per agent."""
        rows = self.tickets.workload_rows()

        buckets: dict[int, dict[TicketStatus, int]] = {}
        meta: dict[int, tuple[str, str]] = {}
        for agent_id, full_name, email, status, count in rows:
            meta[agent_id] = (full_name, email)
            bucket = buckets.setdefault(agent_id, {s: 0 for s in TicketStatus})
            if status is not None:
                bucket[status] = int(count)

        workload: list[AgentWorkload] = []
        for agent_id, (full_name, email) in meta.items():
            bucket = buckets[agent_id]
            workload.append(
                AgentWorkload(
                    agent_id=agent_id,
                    full_name=full_name,
                    email=email,
                    assigned_total=sum(bucket.values()),
                    open=bucket[TicketStatus.OPEN],
                    in_progress=bucket[TicketStatus.IN_PROGRESS],
                    waiting_for_customer=bucket[TicketStatus.WAITING_FOR_CUSTOMER],
                    resolved=bucket[TicketStatus.RESOLVED],
                )
            )
        return workload

    # --- Agent -------------------------------------------------------------
    def agent_dashboard(self, agent: User) -> AgentDashboard:
        scope = {"assigned_agent_id": agent.id}
        by_status = self.tickets.count_grouped(Ticket.status, TicketStatus, **scope)
        by_priority = self.tickets.count_grouped(Ticket.priority, TicketPriority, **scope)
        recent = self.tickets.list_recent(order_by="updated_at", limit=RECENT_LIMIT, **scope)

        return AgentDashboard(
            assigned_total=self.tickets.count_tickets(**scope),
            open_tickets=by_status[TicketStatus.OPEN.value],
            in_progress_tickets=by_status[TicketStatus.IN_PROGRESS.value],
            waiting_tickets=by_status[TicketStatus.WAITING_FOR_CUSTOMER.value],
            resolved_tickets=by_status[TicketStatus.RESOLVED.value],
            tickets_by_priority=by_priority,
            recently_updated=[TicketRead.model_validate(t) for t in recent],
        )

    # --- Customer ----------------------------------------------------------
    def customer_dashboard(self, customer: User) -> CustomerDashboard:
        scope = {"customer_id": customer.id}
        by_status = self.tickets.count_grouped(Ticket.status, TicketStatus, **scope)
        recent = self.tickets.list_recent(order_by="created_at", limit=RECENT_LIMIT, **scope)

        return CustomerDashboard(
            total_tickets=self.tickets.count_tickets(**scope),
            open_tickets=by_status[TicketStatus.OPEN.value],
            in_progress_tickets=by_status[TicketStatus.IN_PROGRESS.value],
            waiting_tickets=by_status[TicketStatus.WAITING_FOR_CUSTOMER.value],
            resolved_tickets=by_status[TicketStatus.RESOLVED.value],
            closed_tickets=by_status[TicketStatus.CLOSED.value],
            tickets_by_status=by_status,
            recently_created=[TicketRead.model_validate(t) for t in recent],
        )
