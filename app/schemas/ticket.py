"""Ticket request / response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.ticket import TicketCategory, TicketPriority, TicketStatus
from app.schemas.user import AgentSummary, UserRead


class TicketCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200, examples=["Cannot reset my password"])
    description: str = Field(min_length=10, max_length=5000)
    category: TicketCategory = TicketCategory.GENERAL
    priority: TicketPriority = TicketPriority.MEDIUM

    @field_validator("title", "description")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


class TicketUpdate(BaseModel):
    """Partial update of the mutable, non-workflow ticket fields.

    Every field is optional; only the values provided are changed. ``status``
    and ``assigned_agent_id`` are intentionally excluded - they have their own
    dedicated endpoints so the workflow rules can be enforced separately.
    """

    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, min_length=10, max_length=5000)
    category: TicketCategory | None = None
    priority: TicketPriority | None = None

    @field_validator("title", "description")
    @classmethod
    def _not_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("must not be blank")
        return value


class TicketStatusUpdate(BaseModel):
    status: TicketStatus


class TicketAssign(BaseModel):
    """Assign a ticket to an agent. ``agent_id=None`` unassigns the ticket."""

    agent_id: int | None = None


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category: TicketCategory
    priority: TicketPriority
    status: TicketStatus
    customer_id: int
    assigned_agent_id: int | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None


class TicketDetail(TicketRead):
    """Ticket with nested customer / agent information for the detail view."""

    customer: UserRead
    assignee: AgentSummary | None


class TicketListQuery(BaseModel):
    """Query parameters for ``GET /tickets`` (bound from the query string)."""

    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    category: TicketCategory | None = None
    assigned_agent_id: int | None = None
    customer_id: int | None = None
    search: str | None = Field(default=None, max_length=200, description="Match title or description")
