from fastapi.testclient import TestClient

from app.adapters.postgres import PostgreSQLAdapter
from app.main import app


def test_health_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "IDMGS"


def test_postgres_adapter_instantiation() -> None:
    adapter = PostgreSQLAdapter("postgresql://user:pass@localhost:5432/db")
    assert adapter.connection_uri == "postgresql://user:pass@localhost:5432/db"
