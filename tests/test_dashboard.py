"""Tests for the database-driven dashboard statistics."""

from tests.conftest import API


def _create(client, headers, *, title, priority="MEDIUM", category="GENERAL"):
    response = client.post(
        f"{API}/tickets",
        json={
            "title": title,
            "description": f"Description for {title}",
            "priority": priority,
            "category": category,
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def _assign(client, ticket_id, agent_id, admin_headers):
    client.patch(
        f"{API}/tickets/{ticket_id}/assign", json={"agent_id": agent_id}, headers=admin_headers
    )


def _set_status(client, ticket_id, status, headers):
    response = client.patch(
        f"{API}/tickets/{ticket_id}/status", json={"status": status}, headers=headers
    )
    assert response.status_code == 200, response.text


def test_admin_dashboard_aggregates_from_database(
    client, admin_headers, agent_factory, customer_factory
):
    agent1, agent1_auth = agent_factory("dash.agent1@supportdesk.example.com", full_name="Agent One")
    agent2, _ = agent_factory("dash.agent2@supportdesk.example.com", full_name="Agent Two")
    _, cust1_auth = customer_factory("dash.cust1@supportdesk.example.com")
    _, _cust2_auth = customer_factory("dash.cust2@supportdesk.example.com")

    ticket_a = _create(client, cust1_auth, title="Ticket A", priority="HIGH")
    ticket_b = _create(client, cust1_auth, title="Ticket B", priority="LOW")
    ticket_c = _create(client, cust1_auth, title="Ticket C", priority="HIGH")

    _assign(client, ticket_a["id"], agent1.id, admin_headers)
    _assign(client, ticket_b["id"], agent1.id, admin_headers)
    _assign(client, ticket_c["id"], agent2.id, admin_headers)
    _set_status(client, ticket_a["id"], "IN_PROGRESS", agent1_auth)

    body = client.get(f"{API}/dashboard/admin", headers=admin_headers).json()

    # 1 admin (fixture) + 2 agents + 2 customers
    assert body["total_users"] == 5
    assert body["total_customers"] == 2
    assert body["total_agents"] == 2
    assert body["total_tickets"] == 3

    assert body["open_tickets"] == 2
    assert body["in_progress_tickets"] == 1
    assert body["resolved_tickets"] == 0
    assert body["closed_tickets"] == 0

    assert body["tickets_by_status"]["OPEN"] == 2
    assert body["tickets_by_status"]["IN_PROGRESS"] == 1
    assert body["tickets_by_status"]["CLOSED"] == 0

    assert body["tickets_by_priority"]["HIGH"] == 2
    assert body["tickets_by_priority"]["LOW"] == 1
    assert body["tickets_by_priority"]["URGENT"] == 0

    workload = {row["agent_id"]: row for row in body["agent_workload"]}
    assert workload[agent1.id]["assigned_total"] == 2
    assert workload[agent1.id]["open"] == 1
    assert workload[agent1.id]["in_progress"] == 1
    assert workload[agent2.id]["assigned_total"] == 1


def test_agent_dashboard_only_counts_own_tickets(
    client, admin_headers, agent_factory, customer_factory
):
    agent, agent_auth = agent_factory("dash.solo.agent@supportdesk.example.com")
    _, cust_auth = customer_factory("dash.owner@supportdesk.example.com")

    ticket_a = _create(client, cust_auth, title="Mine A", priority="URGENT")
    ticket_b = _create(client, cust_auth, title="Mine B")
    _create(client, cust_auth, title="Unassigned C")

    _assign(client, ticket_a["id"], agent.id, admin_headers)
    _assign(client, ticket_b["id"], agent.id, admin_headers)
    _set_status(client, ticket_a["id"], "IN_PROGRESS", agent_auth)

    body = client.get(f"{API}/dashboard/agent", headers=agent_auth).json()
    assert body["assigned_total"] == 2
    assert body["open_tickets"] == 1
    assert body["in_progress_tickets"] == 1
    assert body["tickets_by_priority"]["URGENT"] == 1
    assert len(body["recently_updated"]) == 2


def test_customer_dashboard_only_counts_own_tickets(
    client, customer_factory
):
    customer, cust_auth = customer_factory("dash.customer@supportdesk.example.com")
    _, other_auth = customer_factory("dash.noise@supportdesk.example.com")

    _create(client, cust_auth, title="My first issue")
    _create(client, cust_auth, title="My second issue")
    _create(client, other_auth, title="Not mine")

    body = client.get(f"{API}/dashboard/customer", headers=cust_auth).json()
    assert body["total_tickets"] == 2
    assert body["open_tickets"] == 2
    assert body["resolved_tickets"] == 0
    assert body["closed_tickets"] == 0
    assert body["tickets_by_status"]["OPEN"] == 2
    assert len(body["recently_created"]) == 2


def test_statistics_reflect_state_changes(
    client, admin_headers, agent_factory, customer_factory
):
    agent, agent_auth = agent_factory("dash.change.agent@supportdesk.example.com")
    _, cust_auth = customer_factory("dash.change.customer@supportdesk.example.com")
    ticket = _create(client, cust_auth, title="Will be resolved")
    _assign(client, ticket["id"], agent.id, admin_headers)

    before = client.get(f"{API}/dashboard/customer", headers=cust_auth).json()
    assert before["open_tickets"] == 1
    assert before["resolved_tickets"] == 0

    _set_status(client, ticket["id"], "RESOLVED", agent_auth)

    after = client.get(f"{API}/dashboard/customer", headers=cust_auth).json()
    assert after["open_tickets"] == 0
    assert after["resolved_tickets"] == 1
