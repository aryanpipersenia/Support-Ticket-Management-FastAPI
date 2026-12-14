"""Authorization / IDOR protection tests across roles."""

from tests.conftest import API

TICKET_PAYLOAD = {
    "title": "Landing page is broken",
    "description": "The hero image does not load on mobile.",
    "category": "TECHNICAL",
    "priority": "MEDIUM",
}


def _open_ticket(client, headers, **overrides):
    payload = {**TICKET_PAYLOAD, **overrides}
    return client.post(f"{API}/tickets", json=payload, headers=headers).json()


# --- Ticket isolation (IDOR) ----------------------------------------------
def test_customer_cannot_read_another_customers_ticket(
    client, customer_headers, customer_factory
):
    ticket = _open_ticket(client, customer_headers)
    _, intruder_auth = customer_factory("intruder@supportdesk.example.com")

    assert client.get(f"{API}/tickets/{ticket['id']}", headers=intruder_auth).status_code == 403


def test_customer_ticket_list_is_scoped_to_self(
    client, customer_headers, customer_factory
):
    mine = _open_ticket(client, customer_headers)
    other_user, other_auth = customer_factory("other.owner@supportdesk.example.com")
    _open_ticket(client, other_auth, title="Someone else's issue")

    body = client.get(f"{API}/tickets", headers=customer_headers).json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == mine["id"]

    other_body = client.get(f"{API}/tickets", headers=other_auth).json()
    assert other_body["total"] == 1
    assert other_body["items"][0]["customer_id"] == other_user.id


def test_agent_cannot_read_unassigned_ticket(client, customer_headers, agent_headers):
    ticket = _open_ticket(client, customer_headers)
    assert client.get(f"{API}/tickets/{ticket['id']}", headers=agent_headers).status_code == 403


def test_agent_can_read_assigned_ticket(client, customer_headers, admin_headers, agent_factory):
    agent, agent_auth = agent_factory("assigned.agent@supportdesk.example.com")
    ticket = _open_ticket(client, customer_headers)
    client.patch(
        f"{API}/tickets/{ticket['id']}/assign", json={"agent_id": agent.id}, headers=admin_headers
    )

    response = client.get(f"{API}/tickets/{ticket['id']}", headers=agent_auth)
    assert response.status_code == 200
    assert response.json()["assigned_agent_id"] == agent.id


def test_agent_ticket_list_is_scoped_to_assignments(
    client, customer_headers, admin_headers, agent_factory
):
    agent, agent_auth = agent_factory("scoped.agent@supportdesk.example.com")
    assigned = _open_ticket(client, customer_headers, title="Assigned to me")
    _open_ticket(client, customer_headers, title="Not assigned to me")

    client.patch(
        f"{API}/tickets/{assigned['id']}/assign",
        json={"agent_id": agent.id},
        headers=admin_headers,
    )

    body = client.get(f"{API}/tickets", headers=agent_auth).json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == assigned["id"]


def test_admin_can_read_any_ticket(client, customer_headers, admin_headers):
    ticket = _open_ticket(client, customer_headers)
    response = client.get(f"{API}/tickets/{ticket['id']}", headers=admin_headers)
    assert response.status_code == 200


# --- User administration ---------------------------------------------------
def test_non_admin_cannot_list_users(client, customer_headers, agent_headers):
    assert client.get(f"{API}/users", headers=customer_headers).status_code == 403
    assert client.get(f"{API}/users", headers=agent_headers).status_code == 403


def test_non_admin_cannot_change_roles(client, customer_headers, agent_headers):
    me = client.get(f"{API}/auth/me", headers=customer_headers).json()
    response = client.patch(
        f"{API}/users/{me['id']}/role", json={"role": "ADMIN"}, headers=customer_headers
    )
    assert response.status_code == 403


def test_non_admin_cannot_change_account_status(client, customer_headers, agent_headers):
    me = client.get(f"{API}/auth/me", headers=customer_headers).json()
    response = client.patch(
        f"{API}/users/{me['id']}/status", json={"is_active": False}, headers=agent_headers
    )
    assert response.status_code == 403


def test_user_may_read_own_profile_but_not_others(client, customer_headers, customer_factory):
    me = client.get(f"{API}/auth/me", headers=customer_headers).json()
    other, _ = customer_factory("private.customer@supportdesk.example.com")

    assert client.get(f"{API}/users/{me['id']}", headers=customer_headers).status_code == 200
    assert client.get(f"{API}/users/{other.id}", headers=customer_headers).status_code == 403


def test_agent_list_requires_admin(client, agent_headers, admin_headers):
    assert client.get(f"{API}/users/agents", headers=agent_headers).status_code == 403
    assert client.get(f"{API}/users/agents", headers=admin_headers).status_code == 200


def test_admin_can_promote_customer_to_agent(client, customer_headers, admin_headers):
    me = client.get(f"{API}/auth/me", headers=customer_headers).json()
    response = client.patch(
        f"{API}/users/{me['id']}/role", json={"role": "AGENT"}, headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["role"] == "AGENT"


def test_admin_cannot_demote_or_deactivate_self(client, admin_headers):
    me = client.get(f"{API}/auth/me", headers=admin_headers).json()
    demote = client.patch(
        f"{API}/users/{me['id']}/role", json={"role": "CUSTOMER"}, headers=admin_headers
    )
    assert demote.status_code == 400

    deactivate = client.patch(
        f"{API}/users/{me['id']}/status", json={"is_active": False}, headers=admin_headers
    )
    assert deactivate.status_code == 400


def test_deactivated_user_token_is_rejected(client, customer_headers, admin_headers):
    me = client.get(f"{API}/auth/me", headers=customer_headers).json()
    response = client.patch(
        f"{API}/users/{me['id']}/status", json={"is_active": False}, headers=admin_headers
    )
    assert response.status_code == 200
    # The token is still cryptographically valid, but the account is disabled.
    assert client.get(f"{API}/auth/me", headers=customer_headers).status_code == 403


# --- Dashboards ------------------------------------------------------------
def test_dashboard_endpoints_enforce_role(client, customer_headers, agent_headers, admin_headers):
    assert client.get(f"{API}/dashboard/admin", headers=customer_headers).status_code == 403
    assert client.get(f"{API}/dashboard/admin", headers=agent_headers).status_code == 403
    assert client.get(f"{API}/dashboard/admin", headers=admin_headers).status_code == 200

    assert client.get(f"{API}/dashboard/agent", headers=customer_headers).status_code == 403
    assert client.get(f"{API}/dashboard/agent", headers=agent_headers).status_code == 200

    assert client.get(f"{API}/dashboard/customer", headers=customer_headers).status_code == 200
    assert client.get(f"{API}/dashboard/customer", headers=agent_headers).status_code == 403
