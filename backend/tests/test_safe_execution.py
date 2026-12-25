from typing import Any

import pytest

from app.adapters.base import DatabaseAdapter, DiscoveredSchema
from app.services.safe_execution import SafeExecutionEngine


class MockExecAdapter(DatabaseAdapter):
    def __init__(self, preview_rows: list[dict[str, Any]]) -> None:
        super().__init__("mock://localhost/test")
        self._preview_rows = preview_rows

    def test_connection(self) -> bool:
        return True

    def discover_schema(self, schema_name: str = "public") -> DiscoveredSchema:
        return DiscoveredSchema(schema_name=schema_name)

    def execute_readonly(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        return self._preview_rows


def test_propose_and_approve_execution() -> None:
    adapter = MockExecAdapter([{"id": 101}, {"id": 102}])
    engine = SafeExecutionEngine(adapter)

    proposal = engine.propose_operation(
        decision_id="DEC-5001",
        operation="remove_duplicates",
        target_table="customers",
        proposed_sql="DELETE FROM customers WHERE id IN (101, 102)",
        preview_sql="SELECT id FROM customers WHERE id IN (101, 102)",
    )
    assert proposal.dry_run_rows == 2
    assert proposal.approval_status == "pending"
    assert proposal.execution_status == "not_executed"
    initial_hash = proposal.trace_hash

    executed = engine.approve_and_execute("DEC-5001", approver="admin_01", approved=True)
    assert executed.approval_status == "approved"
    assert executed.execution_status == "executed_verified"
    assert executed.approver == "admin_01"
    assert executed.trace_hash != initial_hash


def test_reject_execution_and_block_policy_modification() -> None:
    adapter = MockExecAdapter([])
    engine = SafeExecutionEngine(adapter)

    with pytest.raises(PermissionError):
        engine.propose_operation(
            decision_id="DEC-5002",
            operation="delete_policy",
            target_table="management_policies",
            proposed_sql="DELETE FROM management_policies WHERE policy_id = 'POL-001'",
        )

    engine.propose_operation(
        decision_id="DEC-5003",
        operation="remove_duplicates",
        target_table="customers",
        proposed_sql="DELETE FROM customers WHERE id = 999",
    )
    rejected = engine.approve_and_execute("DEC-5003", approver="admin_01", approved=False)
    assert rejected.approval_status == "rejected"
    assert rejected.execution_status == "cancelled"
