"""Seed the database with demo accounts and sample tickets.

Run from the project root:

    python -m scripts.seed_data

or, equivalently:

    python scripts\\seed_data.py

The script is *idempotent*: running it twice will not create duplicate users or
tickets. Demo accounts are only inserted when their email does not yet exist,
and tickets are inserted only when a ticket with the same title is missing.

Credentials come from the ``SEED_DEFAULT_PASSWORD`` environment variable. A
development-only default is used when it is not set, so no real secret is ever
hardcoded into production configuration.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Allow running this file directly (python scripts/seed_data.py) by ensuring the
# project root is importable - not only when invoked as a module.
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.database.session import SessionLocal  # noqa: E402
from app.models.comment import Comment  # noqa: E402
from app.models.ticket import Ticket, TicketCategory, TicketPriority, TicketStatus  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402

# --- Demo configuration -----------------------------------------------------
# These are *demo* identifiers, not production credentials. The password is
# taken from the environment so it can be rotated without editing code.
DEMO_PASSWORD = os.getenv("SEED_DEFAULT_PASSWORD", "Passw0rd123")

USERS: list[dict[str, object]] = [
    {"email": "admin@supportdesk.example.com", "full_name": "Ada Admin", "role": UserRole.ADMIN},
    {"email": "agent1@supportdesk.example.com", "full_name": "Alex Agent", "role": UserRole.AGENT},
    {"email": "agent2@supportdesk.example.com", "full_name": "Bianca Brooks", "role": UserRole.AGENT},
    {
        "email": "customer1@supportdesk.example.com",
        "full_name": "Cara Customer",
        "role": UserRole.CUSTOMER,
    },
    {
        "email": "customer2@supportdesk.example.com",
        "full_name": "Dan Delgado",
        "role": UserRole.CUSTOMER,
    },
]


def get_or_create_user(
    db: Session, *, email: str, full_name: str, role: UserRole
) -> tuple[User, bool]:
    """Return ``(user, created)`` for the given email, creating it if needed."""
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        return existing, False

    user = User(
        email=email,
        full_name=full_name,
        hashed_password=hash_password(DEMO_PASSWORD),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()  # assign an id without committing yet
    return user, True


def seed_users(db: Session) -> dict[str, User]:
    """Create the demo users and return them keyed by email."""
    users: dict[str, User] = {}
    for spec in USERS:
        user, created = get_or_create_user(
            db,
            email=str(spec["email"]),
            full_name=str(spec["full_name"]),
            role=spec["role"],  # type: ignore[arg-type]
        )
        users[user.email] = user
        print(f"  [{'created' if created else 'exists '}] user {user.email} ({user.role.value})")
    return users


def _create_ticket_if_missing(db: Session, **fields: object) -> tuple[Ticket, bool]:
    """Insert a ticket unless one with the same title already exists."""
    existing = db.scalar(select(Ticket).where(Ticket.title == fields["title"]))
    if existing is not None:
        return existing, False

    ticket = Ticket(**fields)  # type: ignore[arg-type]
    db.add(ticket)
    db.flush()
    return ticket, True


def seed_tickets(db: Session, users: dict[str, User]) -> dict[str, Ticket]:
    """Create a spread of sample tickets across statuses, priorities and agents."""
    admin = users["admin@supportdesk.example.com"]
    agent1 = users["agent1@supportdesk.example.com"]
    agent2 = users["agent2@supportdesk.example.com"]
    customer1 = users["customer1@supportdesk.example.com"]
    customer2 = users["customer2@supportdesk.example.com"]

    now = datetime.now(timezone.utc)

    # (title, description, category, priority, status, customer, agent, resolved_at)
    specs = [
        (
            "Cannot log in to my account",
            "I keep getting 'invalid credentials' even though my password is correct.",
            TicketCategory.ACCOUNT,
            TicketPriority.HIGH,
            TicketStatus.OPEN,
            customer1,
            None,
            None,
        ),
        (
            "Invoice shows the wrong amount",
            "My latest invoice was billed twice for the same month.",
            TicketCategory.BILLING,
            TicketPriority.URGENT,
            TicketStatus.IN_PROGRESS,
            customer1,
            agent1,
            None,
        ),
        (
            "App crashes when exporting reports",
            "Exporting a CSV report closes the application immediately.",
            TicketCategory.TECHNICAL,
            TicketPriority.MEDIUM,
            TicketStatus.WAITING_FOR_CUSTOMER,
            customer2,
            agent1,
            None,
        ),
        (
            "Feature request: dark mode",
            "It would be great to have a dark theme for evening work.",
            TicketCategory.FEATURE_REQUEST,
            TicketPriority.LOW,
            TicketStatus.OPEN,
            customer2,
            None,
            None,
        ),
        (
            "Password reset email never arrives",
            "I requested a reset three times and nothing was delivered.",
            TicketCategory.ACCOUNT,
            TicketPriority.HIGH,
            TicketStatus.RESOLVED,
            customer1,
            agent2,
            now - timedelta(days=1),
        ),
        (
            "How do I add a teammate?",
            "Please explain how to invite another user to our workspace.",
            TicketCategory.GENERAL,
            TicketPriority.LOW,
            TicketStatus.CLOSED,
            customer2,
            agent2,
            now - timedelta(days=3),
        ),
        (
            "Data import fails for large files",
            "Uploading a 200MB file returns a server error after a few seconds.",
            TicketCategory.TECHNICAL,
            TicketPriority.HIGH,
            TicketStatus.IN_PROGRESS,
            customer1,
            agent2,
            None,
        ),
        (
            "Billing address cannot be updated",
            "Saving a new billing address silently fails.",
            TicketCategory.BILLING,
            TicketPriority.MEDIUM,
            TicketStatus.OPEN,
            customer2,
            None,
            None,
        ),
    ]

    tickets: dict[str, Ticket] = {}
    for (
        title,
        description,
        category,
        priority,
        ticket_status,
        customer,
        agent,
        resolved_at,
    ) in specs:
        ticket, created = _create_ticket_if_missing(
            db,
            title=title,
            description=description,
            category=category,
            priority=priority,
            status=ticket_status,
            customer_id=customer.id,
            assigned_agent_id=agent.id if agent else None,
            resolved_at=resolved_at,
        )
        tickets[title] = ticket
        owner = agent.email.split("@")[0] if agent else "unassigned"
        print(
            f"  [{'created' if created else 'exists '}] ticket #{ticket.id} "
            f"'{title}' ({ticket_status.value}, {owner})"
        )
    return tickets


def seed_comments(db: Session, users: dict[str, User], tickets: dict[str, Ticket]) -> int:
    """Add a short conversation to a couple of tickets. Returns rows created."""
    agent1 = users["agent1@supportdesk.example.com"]
    customer1 = users["customer1@supportdesk.example.com"]

    # (ticket title, author, content)
    specs = [
        (
            "Invoice shows the wrong amount",
            customer1,
            "Any update on this? The double charge is still showing.",
        ),
        (
            "Invoice shows the wrong amount",
            agent1,
            "Thanks for flagging it - I have escalated the duplicate charge to billing.",
        ),
        (
            "Invoice shows the wrong amount",
            customer1,
            "Great, thank you. Please keep me posted.",
        ),
        (
            "App crashes when exporting reports",
            agent1,
            "Could you confirm your operating system and application version?",
        ),
    ]

    created = 0
    for title, author, content in specs:
        ticket = tickets[title]
        already = db.scalar(
            select(Comment).where(
                Comment.ticket_id == ticket.id,
                Comment.author_id == author.id,
                Comment.content == content,
            )
        )
        if already is not None:
            continue
        db.add(Comment(ticket_id=ticket.id, author_id=author.id, content=content))
        created += 1
    print(f"  [comments] {created} new comment(s) added")
    return created


def main() -> None:
    print("Seeding SupportDesk demo data...")
    print(f"  Using demo password from SEED_DEFAULT_PASSWORD ({'custom' if os.getenv('SEED_DEFAULT_PASSWORD') else 'default'}).")
    db = SessionLocal()
    try:
        users = seed_users(db)
        tickets = seed_tickets(db, users)
        seed_comments(db, users, tickets)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    print("\nDone. Demo logins (password for every account shown below):")
    print(f"  password: {DEMO_PASSWORD}")
    for spec in USERS:
        print(f"  - {spec['role'].value:<8} {spec['email']}")  # type: ignore[union-attr]


if __name__ == "__main__":
    main()
