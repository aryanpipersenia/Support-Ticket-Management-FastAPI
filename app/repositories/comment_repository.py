"""Database access for the ``comments`` table."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.comment import Comment


class CommentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, comment_id: int) -> Comment | None:
        return self.db.get(Comment, comment_id)

    def get_with_author(self, comment_id: int) -> Comment | None:
        stmt = (
            select(Comment)
            .options(joinedload(Comment.author))
            .where(Comment.id == comment_id)
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def list_for_ticket(
        self, ticket_id: int, *, offset: int = 0, limit: int = 50
    ) -> list[Comment]:
        stmt = (
            select(Comment)
            .options(joinedload(Comment.author))
            .where(Comment.ticket_id == ticket_id)
            .order_by(Comment.created_at.asc(), Comment.id.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(self.db.execute(stmt).unique().scalars().all())

    def count_for_ticket(self, ticket_id: int) -> int:
        stmt = select(func.count()).select_from(Comment).where(Comment.ticket_id == ticket_id)
        return int(self.db.execute(stmt).scalar_one())

    def create(self, *, ticket_id: int, author_id: int, content: str) -> Comment:
        comment = Comment(ticket_id=ticket_id, author_id=author_id, content=content)
        self.db.add(comment)
        self.db.flush()
        self.db.refresh(comment)
        return comment
