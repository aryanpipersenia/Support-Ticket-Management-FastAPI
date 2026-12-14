"""Comment endpoints - the conversation attached to a ticket."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentDetail
from app.schemas.common import Page
from app.services.comment_service import CommentService

router = APIRouter(prefix="/tickets/{ticket_id}/comments", tags=["Comments"])


@router.post(
    "",
    response_model=CommentDetail,
    status_code=status.HTTP_201_CREATED,
    summary="Add a comment to a ticket (must have access to the ticket)",
)
def add_comment(
    ticket_id: int,
    payload: CommentCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return CommentService(db).add_comment(ticket_id, payload, user=current_user)


@router.get(
    "",
    response_model=Page[CommentDetail],
    summary="List a ticket's comments (must have access to the ticket)",
)
def list_comments(
    ticket_id: int,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> Page[CommentDetail]:
    items, total, current_page, pages = CommentService(db).list_comments(
        ticket_id, user=current_user, page=page, size=size
    )
    return Page[CommentDetail](
        items=[CommentDetail.model_validate(c) for c in items],
        total=total,
        page=current_page,
        size=size,
        pages=pages,
    )
