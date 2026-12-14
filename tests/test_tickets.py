"""Tests for ticket CRUD, assignment, workflow, filtering and pagination."""

from app.models.user import UserRole

from tests.conftest import API


def _create_ticket(client, headers, **overrides):
    payload = {
        "title": "Cannot log in to my account",
        "description": "Every attempt returns an invalid password error.",
        "category": "ACCOUNT",
        "priority": "MEDIUM",
    }
    payload.update(overrides)
    return client.post(f"{API}/tickets", json=payload, headers=headers)


def test_customer_can_create_ticket(client, customer_headers):
    response = _create_ticket(client, customer_headers)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "OPEN"
    assert body["assigned_agent_id"] is None
    assert body["resolved_at"] is None
    assert body["priority"] == "MEDIUM"


def test_agent_and_admin_cannot_create_ticket(client, agent_headers, admin_headers):
    assert _create_ticket(client, agent_headers).status_code == 403
    assert _create_ticket(client, admin_headers).status_code == 403


def test_create_ticket_rejects_empty_fields(client, customer_headers):
    response = _create_ticket(client, customer_headers, title="  ", description="   ")
    assert response.status_code == 422


def test_admin_can_assign_ticket_to_agent(client, customer_headers, admin_headers, make_user):
    agent = make_user(email="worker@supportdesk.example.com", role=UserRole.AGENT, full_name="Worker")
    ticket_id = _create_ticket(client, customer_headers).json()["id"]

    response = client.patch(
        f"{API}/tickets/{ticket_id}/assign",
        json={"agent_id": agent.id},
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["assigned_agent_id"] == agent.id
    assert response.json()["assignee"]["id"] == agent.id


def test_assign_rejects_non_agent_user(client, customer_headers, admin_headers, make_user):
    another_customer = make_user(email="plain@supportdesk.example.com", role=UserRole.CUSTOMER)
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    response = client.patch(
        f"{API}/tickets/{ticket_id}/assign",
        json={"agent_id": another_customer.id},
        headers=admin_headers,
    )
    assert response.status_code == 400


def test_assign_rejects_inactive_agent(client, customer_headers, admin_headers, make_user):
    inactive = make_user(email="sleeper@supportdesk.example.com", role=UserRole.AGENT, is_active=False)
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    response = client.patch(
        f"{API}/tickets/{ticket_id}/assign",
        json={"agent_id": inactive.id},
        headers=admin_headers,
    )
    assert response.status_code == 400


def test_assign_rejects_unknown_agent(client, customer_headers, admin_headers):
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    response = client.patch(
        f"{API}/tickets/{ticket_id}/assign",
        json={"agent_id": 999999},
        headers=admin_headers,
    )
    assert response.status_code == 404


def test_customer_cannot_assign_ticket(client, customer_headers, agent_factory):
    agent, _ = agent_factory("assign.target@supportdesk.example.com")
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    response = client.patch(
        f"{API}/tickets/{ticket_id}/assign",
        json={"agent_id": agent.id},
        headers=customer_headers,
    )
    assert response.status_code == 403


def test_admin_can_unassign_ticket(client, customer_headers, admin_headers, agent_factory):
    agent, _ = agent_factory("unassign.agent@supportdesk.example.com")
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    client.patch(
        f"{API}/tickets/{ticket_id}/assign", json={"agent_id": agent.id}, headers=admin_headers
    )
    response = client.patch(
        f"{API}/tickets/{ticket_id}/assign", json={"agent_id": None}, headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["assigned_agent_id"] is None


def test_full_status_workflow(client, customer_headers, admin_headers, agent_factory):
    agent, agent_auth = agent_factory("flow.agent@supportdesk.example.com")
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    client.patch(
        f"{API}/tickets/{ticket_id}/assign", json={"agent_id": agent.id}, headers=admin_headers
    )

    # OPEN -> IN_PROGRESS
    response = client.patch(
        f"{API}/tickets/{ticket_id}/status", json={"status": "IN_PROGRESS"}, headers=agent_auth
    )
    assert response.status_code == 200
    assert response.json()["status"] == "IN_PROGRESS"

    # IN_PROGRESS -> RESOLVED, resolved_at populated
    response = client.patch(
        f"{API}/tickets/{ticket_id}/status", json={"status": "RESOLVED"}, headers=agent_auth
    )
    assert response.status_code == 200
    assert response.json()["resolved_at"] is not None

    # Customer confirms resolution: RESOLVED -> CLOSED
    response = client.patch(
        f"{API}/tickets/{ticket_id}/status", json={"status": "CLOSED"}, headers=customer_headers
    )
    assert response.status_code == 200
    assert response.json()["status"] == "CLOSED"


def test_reopening_resolved_ticket_clears_resolved_at(
    client, customer_headers, admin_headers, agent_factory
):
    agent, agent_auth = agent_factory("reopen.agent@supportdesk.example.com")
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    client.patch(
        f"{API}/tickets/{ticket_id}/assign", json={"agent_id": agent.id}, headers=admin_headers
    )
    client.patch(f"{API}/tickets/{ticket_id}/status", json={"status": "RESOLVED"}, headers=agent_auth)

    response = client.patch(
        f"{API}/tickets/{ticket_id}/status", json={"status": "IN_PROGRESS"}, headers=agent_auth
    )
    assert response.status_code == 200
    assert response.json()["resolved_at"] is None


def test_invalid_transition_is_rejected(client, customer_headers, admin_headers, agent_factory):
    agent, agent_auth = agent_factory("invalid.agent@supportdesk.example.com")
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    client.patch(
        f"{API}/tickets/{ticket_id}/assign", json={"agent_id": agent.id}, headers=admin_headers
    )
    client.patch(f"{API}/tickets/{ticket_id}/status", json={"status": "RESOLVED"}, headers=agent_auth)

    # RESOLVED -> WAITING_FOR_CUSTOMER is not an allowed agent transition.
    response = client.patch(
        f"{API}/tickets/{ticket_id}/status",
        json={"status": "WAITING_FOR_CUSTOMER"},
        headers=agent_auth,
    )
    assert response.status_code == 400


def test_customer_cannot_change_status_of_open_ticket(client, customer_headers):
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    response = client.patch(
        f"{API}/tickets/{ticket_id}/status", json={"status": "CLOSED"}, headers=customer_headers
    )
    assert response.status_code == 403


def test_customer_can_edit_own_open_ticket(client, customer_headers):
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    response = client.patch(
        f"{API}/tickets/{ticket_id}",
        json={"title": "Updated title", "priority": "HIGH"},
        headers=customer_headers,
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Updated title"
    assert response.json()["priority"] == "HIGH"


def test_customer_cannot_edit_ticket_once_in_progress(
    client, customer_headers, admin_headers, agent_factory
):
    agent, agent_auth = agent_factory("edit.agent@supportdesk.example.com")
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    client.patch(
        f"{API}/tickets/{ticket_id}/assign", json={"agent_id": agent.id}, headers=admin_headers
    )
    client.patch(
        f"{API}/tickets/{ticket_id}/status", json={"status": "IN_PROGRESS"}, headers=agent_auth
    )

    response = client.patch(
        f"{API}/tickets/{ticket_id}", json={"title": "Too late"}, headers=customer_headers
    )
    assert response.status_code == 403


def test_agent_may_only_edit_priority_and_category(
    client, customer_headers, admin_headers, agent_factory
):
    agent, agent_auth = agent_factory("triage.agent@supportdesk.example.com")
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    client.patch(
        f"{API}/tickets/{ticket_id}/assign", json={"agent_id": agent.id}, headers=admin_headers
    )

    ok = client.patch(f"{API}/tickets/{ticket_id}", json={"priority": "URGENT"}, headers=agent_auth)
    assert ok.status_code == 200
    assert ok.json()["priority"] == "URGENT"

    forbidden = client.patch(
        f"{API}/tickets/{ticket_id}", json={"title": "Rewritten"}, headers=agent_auth
    )
    assert forbidden.status_code == 403


def test_pagination_and_total(client, customer_headers):
    for index in range(7):
        _create_ticket(client, customer_headers, title=f"Ticket number {index}")

    response = client.get(f"{API}/tickets?page=1&size=3", headers=customer_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 7
    assert body["size"] == 3
    assert body["page"] == 1
    assert body["pages"] == 3
    assert len(body["items"]) == 3

    last_page = client.get(f"{API}/tickets?page=3&size=3", headers=customer_headers).json()
    assert len(last_page["items"]) == 1


def test_filter_by_status_priority_category_and_search(client, customer_headers):
    _create_ticket(
        client, customer_headers, title="Printer jam", category="TECHNICAL", priority="HIGH"
    )
    _create_ticket(
        client, customer_headers, title="Refund request", category="BILLING", priority="LOW"
    )

    by_priority = client.get(f"{API}/tickets?priority=HIGH", headers=customer_headers).json()
    assert by_priority["total"] == 1
    assert by_priority["items"][0]["title"] == "Printer jam"

    by_category = client.get(f"{API}/tickets?category=BILLING", headers=customer_headers).json()
    assert by_category["total"] == 1

    by_status = client.get(f"{API}/tickets?status=OPEN", headers=customer_headers).json()
    assert by_status["total"] == 2

    searched = client.get(f"{API}/tickets?search=refund", headers=customer_headers).json()
    assert searched["total"] == 1


def test_sort_by_priority_uses_business_order(client, customer_headers):
    _create_ticket(client, customer_headers, title="Low one", priority="LOW")
    _create_ticket(client, customer_headers, title="Urgent one", priority="URGENT")
    _create_ticket(client, customer_headers, title="Medium one", priority="MEDIUM")

    response = client.get(
        f"{API}/tickets?sort_by=priority&sort_dir=desc", headers=customer_headers
    )
    priorities = [item["priority"] for item in response.json()["items"]]
    assert priorities == ["URGENT", "MEDIUM", "LOW"]


def test_invalid_enum_filter_is_rejected(client, customer_headers):
    response = client.get(f"{API}/tickets?status=NOT_A_STATUS", headers=customer_headers)
    assert response.status_code == 422


def test_admin_can_delete_ticket(client, customer_headers, admin_headers):
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    response = client.delete(f"{API}/tickets/{ticket_id}", headers=admin_headers)
    assert response.status_code == 204
    assert client.get(f"{API}/tickets/{ticket_id}", headers=admin_headers).status_code == 404


def test_customer_can_delete_own_open_ticket(client, customer_headers):
    ticket_id = _create_ticket(client, customer_headers).json()["id"]
    assert (
        client.delete(f"{API}/tickets/{ticket_id}", headers=customer_headers).status_code == 204
    )


def test_get_unknown_ticket_returns_404(client, customer_headers):
    assert client.get(f"{API}/tickets/424242", headers=customer_headers).status_code == 404
