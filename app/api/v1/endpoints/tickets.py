"""Ticket endpoints: create, list, detail, update, status, assign, delete."""

from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user, require_roles
from app.database.session import get_db
from app.models.ticket import TicketCategory, TicketPriority, TicketStatus
from app.models.user import User, UserRole
from app.schemas.common import Page
from app.schemas.ticket import (
    TicketAssign,
    TicketCreate,
    TicketDetail,
    TicketListQuery,
    TicketRead,
    TicketStatusUpdate,
    TicketUpdate,
)
from app.services.ticket_service import TicketService

router = APIRouter(prefix="/tickets", tags=["Tickets"])

SortField = Literal["created_at", "updated_at", "priority", "status", "id"]
SortDir = Literal["asc", "desc"]


@router.post(
    "",
    response_model=TicketRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a support ticket (customers only)",
)
def create_ticket(
    payload: TicketCreate,
    current_user: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    return TicketService(db).create_ticket(payload, customer=current_user)


@router.get(
    "",
    response_model=Page[TicketRead],
    summary="List tickets (scoped by role) with filtering, sorting and pagination",
)
def list_tickets(
    status_: TicketStatus | None = Query(default=None, alias="status"),
    priority: TicketPriority | None = Query(default=None),
    category: TicketCategory | None = Query(default=None),
    assigned_agent_id: int | None = Query(default=None),
    customer_id: int | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200),
    sort_by: SortField = Query(default="created_at"),
    sort_dir: SortDir = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> Page[TicketRead]:
    query = TicketListQuery(
        status=status_,
        priority=priority,
        category=category,
        assigned_agent_id=assigned_agent_id,
        customer_id=customer_id,
        search=search,
    )
    items, total, current_page, pages = TicketService(db).list_tickets(
        query,
        user=current_user,
        page=page,
        size=size,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )
    return Page[TicketRead](
        items=[TicketRead.model_validate(t) for t in items],
        total=total,
        page=current_page,
        size=size,
        pages=pages,
    )


@router.get("/{ticket_id}", response_model=TicketDetail, summary="Get a ticket by id")
def get_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return TicketService(db).get_ticket(ticket_id, user=current_user)


@router.patch("/{ticket_id}", response_model=TicketRead, summary="Update ticket fields")
def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return TicketService(db).update_ticket(ticket_id, payload, user=current_user)


@router.patch(
    "/{ticket_id}/status",
    response_model=TicketRead,
    summary="Change a ticket's status (workflow rules apply)",
)
def update_ticket_status(
    ticket_id: int,
    payload: TicketStatusUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return TicketService(db).change_status(ticket_id, payload.status, user=current_user)


@router.patch(
    "/{ticket_id}/assign",
    response_model=TicketDetail,
    summary="Assign or reassign a ticket to an agent (admin only)",
)
def assign_ticket(
    ticket_id: int,
    payload: TicketAssign,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return TicketService(db).assign_ticket(ticket_id, payload.agent_id, admin=current_user)


@router.delete(
    "/{ticket_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a ticket (admin, or the owning customer while OPEN/CLOSED)",
)
def delete_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> Response:
    TicketService(db).delete_ticket(ticket_id, user=current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
