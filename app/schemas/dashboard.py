"""Dashboard / statistics response schemas - one per role."""

from pydantic import BaseModel

from app.schemas.ticket import TicketRead


class AgentWorkload(BaseModel):
    """Per-agent ticket counts, used by the admin workload table."""

    agent_id: int
    full_name: str
    email: str
    assigned_total: int
    open: int
    in_progress: int
    waiting_for_customer: int
    resolved: int


class AdminDashboard(BaseModel):
    total_users: int
    total_customers: int
    total_agents: int
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    waiting_tickets: int
    resolved_tickets: int
    closed_tickets: int
    tickets_by_status: dict[str, int]
    tickets_by_priority: dict[str, int]
    tickets_by_category: dict[str, int]
    agent_workload: list[AgentWorkload]


class AgentDashboard(BaseModel):
    assigned_total: int
    open_tickets: int
    in_progress_tickets: int
    waiting_tickets: int
    resolved_tickets: int
    tickets_by_priority: dict[str, int]
    recently_updated: list[TicketRead]


class CustomerDashboard(BaseModel):
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    waiting_tickets: int
    resolved_tickets: int
    closed_tickets: int
    tickets_by_status: dict[str, int]
    recently_created: list[TicketRead]
