import sqlite3
from typing import Any

from fastapi.testclient import TestClient

from app.adapters.base import DatabaseAdapter, DiscoveredSchema
from app.main import app
from app.services.agent import DatabaseManagementAgent
from app.services.audit_lineage import compute_hash, extract_table_lineage, mask_sensitive_fields
from app.services.quality_engine import QualityEngine
from app.services.safe_execution import SafeExecutionEngine


class SQLiteStressAdapter(DatabaseAdapter):
    """In-memory SQLite adapter seeded with massive fake data for E2E testing."""

    def __init__(self) -> None:
        super().__init__("sqlite:///:memory:")
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self._seed_massive_data()

    def _seed_massive_data(self) -> None:
        cur = self.conn.cursor()
        cur.execute("CREATE TABLE customers (id INTEGER PRIMARY KEY, email TEXT, name TEXT)")
        cur.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, amount REAL)")

        # 10,000 customers: 200 duplicate emails, 100 NULL emails
        customers = []
        for i in range(1, 10001):
            if i <= 100:
                email = None
            elif i <= 300:
                email = f"dup_{i % 100}@example.com"  # 200 rows -> 100 unique * 2 = 100 extra dupes
            else:
                email = f"user_{i}@example.com"
            customers.append((i, email, f"Customer {i}"))
        cur.executemany("INSERT INTO customers VALUES (?, ?, ?)", customers)

        # 5,000 orders: 50 orphaned customer_ids (> 10000)
        orders = [
            (i, 99999 + i if i <= 50 else (i % 10000) + 1, float(i * 10))
            for i in range(1, 5001)
        ]
        cur.executemany("INSERT INTO orders VALUES (?, ?, ?)", orders)
        self.conn.commit()

    def test_connection(self) -> bool:
        return True

    def discover_schema(self, schema_name: str = "public") -> DiscoveredSchema:
        return DiscoveredSchema(schema_name=schema_name)

    def execute_readonly(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute(sql)
        return [dict(row) for row in cur.fetchall()]


def test_massive_fake_data_all_features() -> None:
    adapter = SQLiteStressAdapter()
    client = TestClient(app)

    # 1. Register app & get random API key
    reg = client.post(
        "/api/apps",
        json={"name": "massive_e2e_db", "engine": "postgresql", "connection_uri": "sqlite:///:memory:"},
    )
    assert reg.status_code == 200
    assert reg.json()["api_key"].startswith("idmgs_")

    # 2. Quality Engine on 10,000 customers & 5,000 orders
    qe = QualityEngine(adapter)
    null_res = qe.validate_nulls("customers", "email")
    assert null_res.total_records == 10000
    assert null_res.failing_records == 100

    dup_res = qe.detect_duplicates("customers", ["email"])
    assert dup_res.total_records == 10000
    assert dup_res.failing_records >= 100

    orphan_res = qe.detect_orphaned_fks("orders", "customer_id", "customers", "id")
    assert orphan_res.total_records == 5000
    assert orphan_res.failing_records == 50

    # 3. Audit, Lineage & Privacy Masking
    lineage = extract_table_lineage("SELECT c.id, o.amount FROM customers c JOIN orders o ON c.id = o.customer_id")
    assert lineage == ["customers", "orders"]
    masked = mask_sensitive_fields({"email": {"old": "a@x.com", "new": "b@x.com"}}, {"email"})
    assert masked["email"]["new"] == "***MASKED***"
    h1 = compute_hash({"event": "seed", "rows": 15000})
    assert len(h1) == 64

    # 4. NL Agent & Layer 0 Governance
    agent = DatabaseManagementAgent()
    blocked = agent.handle_request("Drop policies", "DELETE FROM management_policies")
    assert blocked.policy_decision is not None and blocked.policy_decision.allowed is False

    # 5. Safe Execution Engine (Dry-run + Approval)
    exec_engine = SafeExecutionEngine(adapter)
    prop = exec_engine.propose_operation(
        decision_id="DEC-MASSIVE-1",
        operation="remove_orphans",
        target_table="orders",
        proposed_sql="DELETE FROM orders WHERE customer_id > 10000",
        preview_sql="SELECT id FROM orders WHERE customer_id > 10000",
    )
    assert prop.dry_run_rows == 50
    done = exec_engine.approve_and_execute("DEC-MASSIVE-1", approver="admin_01", approved=True)
    assert done.execution_status == "executed_verified"
