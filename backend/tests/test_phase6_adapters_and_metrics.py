from fastapi.testclient import TestClient

from app.adapters.mysql import MySQLAdapter
from app.main import app
from app.models.backup import BackupRecord


def test_metrics_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "idmgs_up 1" in response.text


def test_mysql_adapter_instantiation() -> None:
    adapter = MySQLAdapter("mysql://user:pass@localhost:3306/db")
    assert adapter.connection_uri == "mysql://user:pass@localhost:3306/db"


def test_backup_record_model() -> None:
    record = BackupRecord(
        backup_id="BKP-001",
        database_id=1,
        storage_uri="gs://idmgs-backups/db1/2026-12-24.sql.gz",
        verified=True,
    )
    assert record.backup_id == "BKP-001"
    assert record.verified is True
