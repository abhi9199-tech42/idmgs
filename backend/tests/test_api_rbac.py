from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_agent_query_endpoint() -> None:
    resp = client.post(
        "/api/agent/query",
        json={
            "user_request": "Find duplicate emails",
            "generated_sql": "SELECT email, COUNT(*) FROM customers GROUP BY email HAVING COUNT(*) > 1",
        },
        headers={"X-Actor-Id": "analyst_1", "X-Actor-Role": "viewer"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["allowed"] is True
    assert data["approval_required"] is False
    assert data["target_tables"] == ["customers"]


def test_approve_requires_operator_or_admin() -> None:
    forbidden = client.post(
        "/api/executions/DEC-5001/approve",
        json={"approved": True},
        headers={"X-Actor-Id": "analyst_1", "X-Actor-Role": "viewer"},
    )
    assert forbidden.status_code == 403

    ok = client.post(
        "/api/executions/DEC-5001/approve",
        json={"approved": True},
        headers={"X-Actor-Id": "admin_01", "X-Actor-Role": "admin"},
    )
    assert ok.status_code == 200
    assert ok.json()["approval_status"] == "approved"


def test_register_and_list_apps() -> None:
    created = client.post(
        "/api/apps",
        json={
            "name": "billing_app",
            "engine": "postgresql",
            "connection_uri": "postgresql://user:pass@localhost:5432/billing",
        },
    )
    assert created.status_code == 200
    assert created.json()["status"] == "active"
    assert created.json()["api_key"].startswith("idmgs_")

    listed = client.get("/api/apps")
    assert listed.status_code == 200
    assert any(a["name"] == "billing_app" for a in listed.json())
