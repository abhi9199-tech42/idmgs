import os
import random
import sqlite3
from typing import Any

from fastapi.testclient import TestClient

from app.adapters.base import DatabaseAdapter, DiscoveredSchema
from app.main import app
from app.services.agent import DatabaseManagementAgent
from app.services.audit_lineage import extract_table_lineage
from app.services.quality_engine import QualityEngine
from app.services.safe_execution import SafeExecutionEngine

DB_PATH = "random_company.db"


class RandomSQLiteAdapter(DatabaseAdapter):
    def __init__(self, db_path: str) -> None:
        super().__init__(f"sqlite:///{db_path}")
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row

    def test_connection(self) -> bool:
        return True

    def discover_schema(self, schema_name: str = "public") -> DiscoveredSchema:
        return DiscoveredSchema(schema_name=schema_name)

    def execute_readonly(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute(sql)
        return [dict(r) for r in cur.fetchall()]


def create_random_db(db_path: str) -> None:
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("CREATE TABLE departments (id INTEGER PRIMARY KEY, name TEXT)")
    cur.execute("CREATE TABLE employees (id INTEGER PRIMARY KEY, email TEXT, dept_id INTEGER)")

    cur.executemany("INSERT INTO departments VALUES (?, ?)", [(1, "Engineering"), (2, "Sales"), (3, "Ops")])

    rows = []
    for i in range(1, 1001):
        email = None if random.random() < 0.03 else f"emp_{random.randint(1, 900)}@company.com"
        dept_id = 999 if random.random() < 0.02 else random.choice([1, 2, 3])
        rows.append((i, email, dept_id))
    cur.executemany("INSERT INTO employees VALUES (?, ?, ?)", rows)
    conn.commit()
    conn.close()


def main() -> None:
    create_random_db(DB_PATH)
    adapter = RandomSQLiteAdapter(DB_PATH)

    client = TestClient(app)
    reg = client.post(
        "/api/apps",
        json={"name": "random_company_db", "engine": "sqlite", "connection_uri": f"sqlite:///{DB_PATH}"},
    ).json()
    print(f"Registered App: {reg['app_id']} | API Key: {reg['api_key']}")

    qe = QualityEngine(adapter)
    print("Nulls:", qe.validate_nulls("employees", "email"))
    print("Duplicates:", qe.detect_duplicates("employees", ["email"]))
    print("Orphaned FKs:", qe.detect_orphaned_fks("employees", "dept_id", "departments", "id"))

    lineage = extract_table_lineage("SELECT e.id, d.name FROM employees e JOIN departments d ON e.dept_id = d.id")
    print("Lineage:", lineage)

    agent = DatabaseManagementAgent()
    print("Agent:", agent.handle_request("Check employees", "SELECT COUNT(*) FROM employees").explanation)

    exec_engine = SafeExecutionEngine(adapter)
    prop = exec_engine.propose_operation(
        "DEC-RAND-1", "remove_orphans", "employees", "DELETE FROM employees WHERE dept_id = 999",
        "SELECT id FROM employees WHERE dept_id = 999",
    )
    print(f"Proposed {prop.decision_id}: {prop.dry_run_rows} orphaned rows found ->", exec_engine.approve_and_execute("DEC-RAND-1", "admin_01", True).execution_status)


if __name__ == "__main__":
    main()
