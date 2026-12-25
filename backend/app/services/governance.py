from dataclasses import dataclass
import re
from typing import Any


@dataclass
class PolicyDecision:
    allowed: bool
    approval_required: bool
    operation: str
    reason: str


def classify_sql_operation(sql: str) -> str:
    """Classify a SQL statement into READ, INSERT, UPDATE, DELETE, or DDL."""
    stripped = sql.strip().lstrip("(").upper()
    if stripped.startswith(("SELECT", "WITH", "EXPLAIN", "SHOW")):
        return "READ"
    if stripped.startswith("INSERT"):
        return "INSERT"
    if stripped.startswith("UPDATE"):
        return "UPDATE"
    if stripped.startswith("DELETE"):
        return "DELETE"
    if re.match(r"^(CREATE|ALTER|DROP|TRUNCATE|RENAME)\b", stripped):
        return "DDL"
    return "UNKNOWN"


def check_policy(
    sql: str,
    target_table: str,
    policies: list[dict[str, Any]] | None = None,
) -> PolicyDecision:
    """Enforce Layer 0 governance rules on a proposed SQL operation."""
    operation = classify_sql_operation(sql)

    # Never allow the agent to modify its own governance policies
    if target_table.lower() == "management_policies" and operation != "READ":
        return PolicyDecision(
            allowed=False,
            approval_required=True,
            operation=operation,
            reason="Agent cannot modify management_policies.",
        )

    if operation == "READ":
        return PolicyDecision(
            allowed=True,
            approval_required=False,
            operation=operation,
            reason="Read-only operations are permitted by default.",
        )

    for pol in policies or []:
        if pol.get("status") == "active" and pol.get("operation") == operation:
            if pol.get("scope") in (target_table, "*"):
                return PolicyDecision(
                    allowed=True,
                    approval_required=bool(pol.get("approval_required", True)),
                    operation=operation,
                    reason=f"Matched policy {pol.get('policy_id', 'unknown')}.",
                )

    return PolicyDecision(
        allowed=True,
        approval_required=True,
        operation=operation,
        reason="Write/destructive operations require explicit human approval.",
    )
