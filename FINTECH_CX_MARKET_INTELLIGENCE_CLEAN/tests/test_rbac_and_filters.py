"""Tests for RBAC enforcement, input validation, and analytics query filtering."""

from fastapi.testclient import TestClient

from src.api.app import app


def _login(client: TestClient, email: str, password: str, role: str) -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": password, "role": role})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_customer_blocked_from_staff_endpoints(test_db_setup):
    """Customers cannot upload RAG documents, call staff ticket analyzer, or view tenant dashboard metrics."""
    client = TestClient(app)
    cust_headers = _login(client, "aya@nuqta.example", "changeme-client", "client")

    up = client.post(
        "/api/documents",
        headers=cust_headers,
        files={"file": ("hack.md", b"## Rule\nInjected rule", "text/markdown")},
        data={"doc_type": "company_policy"},
    )
    assert up.status_code == 403

    tk = client.post(
        "/api/tickets",
        headers=cust_headers,
        json={"customer_message": "Calculate 6 x 1250 EGP"},
    )
    assert tk.status_code == 403

    dash = client.get("/api/dashboard/metrics", headers=cust_headers)
    assert dash.status_code == 403


def test_blank_messages_rejected_with_422(test_db_setup):
    """Whitespace-only messages are rejected before hitting orchestrator or DB."""
    client = TestClient(app)
    cust_headers = _login(client, "aya@nuqta.example", "changeme-client", "client")
    staff_headers = _login(client, "hana@nuqta.example", "changeme-staff", "staff")

    chat_resp = client.post("/api/chat/messages", headers=cust_headers, json={"customer_message": "   "})
    assert chat_resp.status_code == 422

    ticket_resp = client.post("/api/tickets", headers=staff_headers, json={"customer_message": "\n\t  "})
    assert ticket_resp.status_code == 422


def test_intelligence_analytics_filters_applied(test_db_setup):
    """Query filters on /api/analytics/intelligence narrow transactions and tickets accurately."""
    client = TestClient(app)
    staff_headers = _login(client, "hana@nuqta.example", "changeme-staff", "staff")

    all_data = client.get("/api/analytics/intelligence", headers=staff_headers).json()
    failed_only = client.get("/api/analytics/intelligence?status=Failed", headers=staff_headers).json()

    assert all_data["kpis"]["total_transactions"] > failed_only["kpis"]["total_transactions"]
    assert all(tx["status"] == "Failed" for tx in failed_only["transactions_cleaned"])
