from dataclasses import dataclass, field
from typing import Any

from app.services.audit_lineage import extract_table_lineage
from app.services.governance import PolicyDecision, check_policy


@dataclass
class AgentResponse:
    user_request: str
    generated_sql: str
    target_tables: list[str] = field(default_factory=list)
    policy_decision: PolicyDecision | None = None
    explanation: str = ""


class DatabaseManagementAgent:
    """Phase 4 AI Management Agent: NL -> SQL -> Governance -> Explanation."""

    def handle_request(
        self,
        user_request: str,
        generated_sql: str,
        policies: list[dict[str, Any]] | None = None,
    ) -> AgentResponse:
        """Process a natural-language request with governance and lineage checks."""
        tables = extract_table_lineage(generated_sql)
        primary_table = tables[0] if tables else "unknown"
        decision = check_policy(generated_sql, primary_table, policies=policies)

        if not decision.allowed:
            explanation = f"Blocked: {decision.reason}"
        elif decision.approval_required:
            explanation = (
                f"Proposed {decision.operation} on {', '.join(tables) or 'target'}. "
                f"Human approval required ({decision.reason})."
            )
        else:
            explanation = (
                f"Read-only {decision.operation} on {', '.join(tables) or 'target'} "
                "is safe to execute."
            )

        return AgentResponse(
            user_request=user_request,
            generated_sql=generated_sql,
            target_tables=tables,
            policy_decision=decision,
            explanation=explanation,
        )
