"""Tests for the ticket comment conversation and its access rules."""

from tests.conftest import API

TICKET_PAYLOAD = {
    "title": "Payment failed",
    "description": "My card was declined but I was still charged.",
    "category": "BILLING",
    "priority": "HIGH",
}


def _open_ticket(client, customer_headers):
    return client.post(f"{API}/tickets", json=TICKET_PAYLOAD, headers=customer_headers).json()["id"]


def _assign(client, ticket_id, agent_id, admin_headers):
    response = client.patch(
        f"{API}/tickets/{ticket_id}/assign", json={"agent_id": agent_id}, headers=admin_headers
    )
    assert response.status_code == 200


def _me_id(client, headers) -> int:
    return client.get(f"{API}/auth/me", headers=headers).json()["id"]


def test_customer_can_comment_on_own_ticket(client, customer_headers):
    ticket_id = _open_ticket(client, customer_headers)
    response = client.post(
        f"{API}/tickets/{ticket_id}/comments",
        json={"content": "Any update on this please?"},
        headers=customer_headers,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["content"] == "Any update on this please?"
    assert body["ticket_id"] == ticket_id
    assert body["author_id"] == _me_id(client, customer_headers)
    assert body["author"]["email"] == "customer@supportdesk.example.com"


def test_comment_author_cannot_be_spoofed(client, customer_headers):
    """A client-supplied author_id must be ignored."""
    ticket_id = _open_ticket(client, customer_headers)
    response = client.post(
        f"{API}/tickets/{ticket_id}/comments",
        json={"content": "Trust me", "author_id": 999999, "ticket_id": 424242},
        headers=customer_headers,
    )
    assert response.status_code == 201
    assert response.json()["author_id"] == _me_id(client, customer_headers)
    assert response.json()["ticket_id"] == ticket_id


def test_blank_comment_is_rejected(client, customer_headers):
    ticket_id = _open_ticket(client, customer_headers)
    response = client.post(
        f"{API}/tickets/{ticket_id}/comments", json={"content": "   "}, headers=customer_headers
    )
    assert response.status_code == 422


def test_agent_can_comment_on_assigned_ticket(client, customer_headers, admin_headers, agent_factory):
    agent, agent_auth = agent_factory("comment.agent@supportdesk.example.com")
    ticket_id = _open_ticket(client, customer_headers)
    _assign(client, ticket_id, agent.id, admin_headers)

    response = client.post(
        f"{API}/tickets/{ticket_id}/comments",
        json={"content": "Looking into this now."},
        headers=agent_auth,
    )
    assert response.status_code == 201
    assert response.json()["author_id"] == agent.id


def test_agent_cannot_comment_on_unassigned_ticket(client, customer_headers, agent_factory):
    _, agent_auth = agent_factory("idle.agent@supportdesk.example.com")
    ticket_id = _open_ticket(client, customer_headers)

    response = client.post(
        f"{API}/tickets/{ticket_id}/comments",
        json={"content": "Sneaky comment"},
        headers=agent_auth,
    )
    assert response.status_code == 403


def test_customer_cannot_comment_on_another_ticket(
    client, customer_headers, customer_factory
):
    ticket_id = _open_ticket(client, customer_headers)
    _, other_auth = customer_factory("other.customer@supportdesk.example.com")

    response = client.post(
        f"{API}/tickets/{ticket_id}/comments",
        json={"content": "Not my ticket"},
        headers=other_auth,
    )
    assert response.status_code == 403


def test_admin_can_comment_on_any_ticket(client, customer_headers, admin_headers):
    ticket_id = _open_ticket(client, customer_headers)
    response = client.post(
        f"{API}/tickets/{ticket_id}/comments",
        json={"content": "Admin note."},
        headers=admin_headers,
    )
    assert response.status_code == 201


def test_conversation_is_ordered_chronologically(
    client, customer_headers, admin_headers, agent_factory
):
    agent, agent_auth = agent_factory("thread.agent@supportdesk.example.com")
    ticket_id = _open_ticket(client, customer_headers)
    _assign(client, ticket_id, agent.id, admin_headers)

    client.post(
        f"{API}/tickets/{ticket_id}/comments", json={"content": "First"}, headers=customer_headers
    )
    client.post(
        f"{API}/tickets/{ticket_id}/comments", json={"content": "Second"}, headers=agent_auth
    )
    client.post(
        f"{API}/tickets/{ticket_id}/comments", json={"content": "Third"}, headers=customer_headers
    )

    response = client.get(f"{API}/tickets/{ticket_id}/comments", headers=customer_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert [c["content"] for c in body["items"]] == ["First", "Second", "Third"]


def test_listing_comments_requires_ticket_access(client, customer_headers, agent_factory):
    _, agent_auth = agent_factory("outsider.agent@supportdesk.example.com")
    ticket_id = _open_ticket(client, customer_headers)
    response = client.get(f"{API}/tickets/{ticket_id}/comments", headers=agent_auth)
    assert response.status_code == 403


def test_comments_on_unknown_ticket_return_404(client, customer_headers):
    response = client.get(f"{API}/tickets/999999/comments", headers=customer_headers)
    assert response.status_code == 404
