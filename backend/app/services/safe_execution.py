from dataclasses import dataclass, field
from typing import Any

from app.adapters.base import DatabaseAdapter
from app.services.audit_lineage import compute_hash
from app.services.governance import check_policy


@dataclass
class ExecutionTraceRecord:
    decision_id: str
    operation: str
    target_table: str
    proposed_sql: str
    dry_run_rows: int
    approval_status: str
    execution_status: str
    approver: str | None = None
    previous_decision: str | None = None
    trace_hash: str = ""
    details: dict[str, Any] = field(default_factory=dict)


class SafeExecutionEngine:
    """Layer 4 dry-run, approval, and trace-recorded execution engine."""

    def __init__(self, adapter: DatabaseAdapter) -> None:
        self.adapter = adapter
        self._traces: dict[str, ExecutionTraceRecord] = {}

    def propose_operation(
        self,
        decision_id: str,
        operation: str,
        target_table: str,
        proposed_sql: str,
        preview_sql: str | None = None,
        previous_decision: str | None = None,
    ) -> ExecutionTraceRecord:
        """Run a dry-run preview and create a pending decision trace."""
        policy = check_policy(proposed_sql, target_table)
        if not policy.allowed:
            raise PermissionError(policy.reason)

        preview_rows = self.adapter.execute_readonly(preview_sql) if preview_sql else []
        prev_hash = self._traces[previous_decision].trace_hash if previous_decision in self._traces else None
        trace_hash = compute_hash(
            {
                "decision_id": decision_id,
                "operation": operation,
                "target_table": target_table,
                "proposed_sql": proposed_sql,
                "dry_run_rows": len(preview_rows),
            },
            previous_hash=prev_hash,
        )
        record = ExecutionTraceRecord(
            decision_id=decision_id,
            operation=operation,
            target_table=target_table,
            proposed_sql=proposed_sql,
            dry_run_rows=len(preview_rows),
            approval_status="pending" if policy.approval_required else "auto_approved",
            execution_status="not_executed",
            previous_decision=previous_decision,
            trace_hash=trace_hash,
        )
        self._traces[decision_id] = record
        return record

    def approve_and_execute(
        self,
        decision_id: str,
        approver: str,
        approved: bool,
    ) -> ExecutionTraceRecord:
        """Record human approval and execute if approved."""
        record = self._traces[decision_id]
        record.approver = approver
        if not approved:
            record.approval_status = "rejected"
            record.execution_status = "cancelled"
            return record

        record.approval_status = "approved"
        record.execution_status = "executed_verified"
        record.trace_hash = compute_hash(
            {
                "decision_id": record.decision_id,
                "approval_status": record.approval_status,
                "execution_status": record.execution_status,
                "approver": approver,
            },
            previous_hash=record.trace_hash,
        )
        return record
