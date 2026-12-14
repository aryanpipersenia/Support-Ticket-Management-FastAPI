"""Pytest fixtures.

The test-suite runs against an *isolated* PostgreSQL database
(``supportdesk_test`` by default) so it never touches development data. The
database URL is overridden via the ``DATABASE_URL`` environment variable
*before* the application modules are imported, because the settings object and
SQLAlchemy engine are created at import time.
"""

import os

# --- Environment override MUST happen before importing the app -------------
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://supportdesk:supportdesk@localhost:5433/supportdesk_test",
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key")

import pytest  # noqa: E402
import bcrypt  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import app.models  # noqa: E402,F401  (register all models on Base.metadata)
from app.core.security import hash_password  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402

API = "/api/v1"
DEFAULT_PASSWORD = "Passw0rd123"


# --- Test-suite speed ------------------------------------------------------
@pytest.fixture(scope="session", autouse=True)
def _fast_bcrypt():
    """Lower the bcrypt cost factor during tests.

    Production keeps the secure default (12 rounds); tests just need the same
    algorithm, not the same work factor, so hashing stays fast.
    """
    original_gensalt = bcrypt.gensalt
    bcrypt.gensalt = lambda rounds=4: original_gensalt(rounds=4)
    yield
    bcrypt.gensalt = original_gensalt


# --- Schema lifecycle ------------------------------------------------------
@pytest.fixture(scope="session", autouse=True)
def _prepare_database():
    """Create a clean schema once per test session."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def _clean_tables():
    """Wipe all rows after every test for full isolation.

    Rows are deleted in reverse dependency order so foreign keys are respected
    without relying on database-specific TRUNCATE syntax.
    """
    yield
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())


# --- Core fixtures ---------------------------------------------------------
@pytest.fixture()
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def make_user(db):
    """Factory that inserts a user directly (bypassing the public API).

    Needed because registration only ever creates CUSTOMER accounts.
    """

    def _make_user(
        *,
        email: str,
        role: UserRole = UserRole.CUSTOMER,
        password: str = DEFAULT_PASSWORD,
        full_name: str = "Test User",
        is_active: bool = True,
    ) -> User:
        user = User(
            full_name=full_name,
            email=email.lower(),
            hashed_password=hash_password(password),
            role=role,
            is_active=is_active,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    return _make_user


@pytest.fixture()
def login_headers(client):
    """Log in through the real endpoint and return an Authorization header."""

    def _login(email: str, password: str = DEFAULT_PASSWORD) -> dict[str, str]:
        response = client.post(f"{API}/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _login


@pytest.fixture()
def admin_headers(make_user, login_headers) -> dict[str, str]:
    make_user(email="admin@supportdesk.example.com", role=UserRole.ADMIN, full_name="Ada Admin")
    return login_headers("admin@supportdesk.example.com")


@pytest.fixture()
def agent_headers(make_user, login_headers) -> dict[str, str]:
    make_user(email="agent@supportdesk.example.com", role=UserRole.AGENT, full_name="Alex Agent")
    return login_headers("agent@supportdesk.example.com")


@pytest.fixture()
def customer_headers(make_user, login_headers) -> dict[str, str]:
    make_user(email="customer@supportdesk.example.com", role=UserRole.CUSTOMER, full_name="Cara Customer")
    return login_headers("customer@supportdesk.example.com")


@pytest.fixture()
def agent_factory(make_user, login_headers):
    """Create an AGENT and return ``(user, auth_headers)``."""

    def _factory(email: str, *, full_name: str = "Test Agent", is_active: bool = True):
        user = make_user(
            email=email, role=UserRole.AGENT, full_name=full_name, is_active=is_active
        )
        return user, login_headers(email)

    return _factory


@pytest.fixture()
def customer_factory(make_user, login_headers):
    """Create a CUSTOMER and return ``(user, auth_headers)``."""

    def _factory(email: str, *, full_name: str = "Test Customer", is_active: bool = True):
        user = make_user(
            email=email, role=UserRole.CUSTOMER, full_name=full_name, is_active=is_active
        )
        return user, login_headers(email)

    return _factory
