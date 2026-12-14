"""Database engine, session factory and the FastAPI session dependency.

The project uses *synchronous* SQLAlchemy throughout. FastAPI runs ``def``
(not ``async def``) endpoints in a threadpool, so a sync Session is safe and
avoids the common pitfall of mixing async endpoints with a blocking DB driver.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# ``pool_pre_ping`` transparently recovers from stale connections that may have
# been dropped by the database or a network hop.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a session and always closes it.

    Committing / rolling back is the responsibility of the service layer so a
    single request can span multiple repository calls in one transaction.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
