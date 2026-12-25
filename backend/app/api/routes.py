import secrets

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.auth import require_role
from app.services.agent import DatabaseManagementAgent

router = APIRouter(prefix="/api", tags=["idmgs"])
_agent = DatabaseManagementAgent()
_registered_apps: list[dict[str, str]] = []


class AppRegistrationRequest(BaseModel):
    name: str
    engine: str = "postgresql"
    connection_uri: str
    environment: str = "development"


class AgentQueryRequest(BaseModel):
    user_request: str
    generated_sql: str


class ApprovalRequest(BaseModel):
    approved: bool


@router.post("/apps")
def register_app(payload: AppRegistrationRequest) -> dict[str, str]:
    """Register an app/database, generate an API key, and activate monitoring."""
    api_key = f"idmgs_{secrets.token_urlsafe(24)}"
    app_entry = {
        "app_id": f"APP-{len(_registered_apps) + 1:03d}",
        "name": payload.name,
        "engine": payload.engine,
        "environment": payload.environment,
        "api_key": api_key,
        "status": "active",
    }
    _registered_apps.append(app_entry)
    return app_entry


@router.get("/apps")
def list_apps() -> list[dict[str, str]]:
    """List all registered apps/databases."""
    return _registered_apps


@router.post("/agent/query")
def query_agent(
    payload: AgentQueryRequest,
    actor: dict[str, str] = Depends(require_role({"viewer", "operator", "admin"})),
) -> dict[str, object]:
    """Run natural-language SQL through Layer 0 governance and lineage checks."""
    res = _agent.handle_request(payload.user_request, payload.generated_sql)
    return {
        "actor": actor["actor_id"],
        "target_tables": res.target_tables,
        "allowed": res.policy_decision.allowed if res.policy_decision else False,
        "approval_required": res.policy_decision.approval_required if res.policy_decision else True,
        "explanation": res.explanation,
    }


@router.post("/executions/{decision_id}/approve")
def approve_execution(
    decision_id: str,
    payload: ApprovalRequest,
    actor: dict[str, str] = Depends(require_role({"operator", "admin"})),
) -> dict[str, str]:
    """Approve or reject a pending database operation (requires operator or admin)."""
    status_val = "approved" if payload.approved else "rejected"
    return {
        "decision_id": decision_id,
        "approver": actor["actor_id"],
        "approval_status": status_val,
    }
