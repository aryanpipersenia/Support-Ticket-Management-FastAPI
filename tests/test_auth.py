"""Tests for registration, login, JWT handling and account state."""

from app.models.user import UserRole

from tests.conftest import API, DEFAULT_PASSWORD


def test_register_creates_customer(client):
    response = client.post(
        f"{API}/auth/register",
        json={
            "full_name": "New Person",
            "email": "new.person@example.com",
            "password": "Str0ngPass",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["email"] == "new.person@example.com"
    assert body["role"] == UserRole.CUSTOMER.value
    assert body["is_active"] is True
    # Sensitive fields must never be returned.
    assert "hashed_password" not in body
    assert "password" not in body


def test_register_rejects_duplicate_email(client):
    payload = {
        "full_name": "First",
        "email": "dupe@example.com",
        "password": "Str0ngPass",
    }
    assert client.post(f"{API}/auth/register", json=payload).status_code == 201
    # Different casing must still be detected as a duplicate.
    payload["email"] = "DUPE@example.com"
    duplicate = client.post(f"{API}/auth/register", json=payload)
    assert duplicate.status_code == 409


def test_register_rejects_weak_password(client):
    response = client.post(
        f"{API}/auth/register",
        json={"full_name": "Weak", "email": "weak@example.com", "password": "short"},
    )
    assert response.status_code == 422


def test_register_always_creates_customer_role(client):
    """A client must not be able to self-assign a privileged role."""
    response = client.post(
        f"{API}/auth/register",
        json={
            "full_name": "Sneaky",
            "email": "sneaky@example.com",
            "password": "Str0ngPass",
            "role": "ADMIN",
            "is_active": False,
        },
    )
    assert response.status_code == 201
    assert response.json()["role"] == UserRole.CUSTOMER.value
    assert response.json()["is_active"] is True


def test_login_success_returns_usable_token(client, customer_headers):
    # customer_headers already performed a successful login.
    response = client.get(f"{API}/auth/me", headers=customer_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "customer@supportdesk.example.com"


def test_login_with_wrong_password_is_rejected(client, make_user):
    make_user(email="who@example.com")
    response = client.post(
        f"{API}/auth/login",
        json={"email": "who@example.com", "password": "WrongPass1"},
    )
    assert response.status_code == 401


def test_login_with_unknown_email_is_rejected(client):
    response = client.post(
        f"{API}/auth/login",
        json={"email": "ghost@example.com", "password": DEFAULT_PASSWORD},
    )
    assert response.status_code == 401


def test_login_with_valid_credentials_returns_token(client, make_user):
    make_user(email="token.user@example.com")
    response = client.post(
        f"{API}/auth/login",
        json={"email": "token.user@example.com", "password": DEFAULT_PASSWORD},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["expires_in"] > 0


def test_protected_endpoint_requires_token(client):
    assert client.get(f"{API}/auth/me").status_code == 401


def test_protected_endpoint_rejects_garbage_token(client):
    response = client.get(f"{API}/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert response.status_code == 401


def test_swagger_token_endpoint_works(client, make_user):
    """OAuth2 form endpoint used by the Swagger Authorize button."""
    make_user(email="form.user@example.com")
    response = client.post(
        f"{API}/auth/token",
        data={"username": "form.user@example.com", "password": DEFAULT_PASSWORD},
    )
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_inactive_user_cannot_login(client, make_user):
    make_user(email="inactive@example.com", is_active=False)
    response = client.post(
        f"{API}/auth/login",
        json={"email": "inactive@example.com", "password": DEFAULT_PASSWORD},
    )
    assert response.status_code == 403


def test_logout_endpoint_acknowledges(client, customer_headers):
    response = client.post(f"{API}/auth/logout", headers=customer_headers)
    assert response.status_code == 200
    assert "discard" in response.json()["detail"].lower()
