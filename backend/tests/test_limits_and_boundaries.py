import sqlite3
from typing import Any

import pytest

from app.adapters.base import DatabaseAdapter, DiscoveredSchema
from app.services.governance import check_policy, classify_sql_operation
from app.services.quality_engine import QualityEngine
from app.services.safe_execution import SafeExecutionEngine


class LimitSQLiteAdapter(DatabaseAdapter):
    def __init__(self, row_count: int) -> None:
        super().__init__("sqlite:///:memory:")
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        cur = self.conn.cursor()
        cur.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, code TEXT)")
        if row_count > 0:
            cur.executemany(
                "INSERT INTO items VALUES (?, ?)",
                [(i, f"code_{i}") for i in range(1, row_count + 1)],
            )
        self.conn.commit()

    def test_connection(self) -> bool:
        return True

    def discover_schema(self, schema_name: str = "public") -> DiscoveredSchema:
        return DiscoveredSchema(schema_name=schema_name)

    def execute_readonly(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute(sql)
        return [dict(r) for r in cur.fetchall()]


def test_empty_table_no_zero_division() -> None:
    qe = QualityEngine(LimitSQLiteAdapter(0))
    res = qe.validate_nulls("items", "code")
    assert res.total_records == 0
    assert res.failing_records == 0
    assert res.score == 1.0


def test_large_100k_rows_quality_check() -> None:
    qe = QualityEngine(LimitSQLiteAdapter(100_000))
    res = qe.validate_nulls("items", "code")
    assert res.total_records == 100_000
    assert res.failing_records == 0
    assert res.score == 1.0


def test_unknown_sql_and_missing_decision_id() -> None:
    assert classify_sql_operation("VACUUM FULL items") == "UNKNOWN"
    pol = check_policy("VACUUM FULL items", "items")
    assert pol.approval_required is True

    engine = SafeExecutionEngine(LimitSQLiteAdapter(0))
    with pytest.raises(KeyError):
        engine.approve_and_execute("DEC-DOES-NOT-EXIST", approver="admin", approved=True)
