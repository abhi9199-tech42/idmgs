from app.services.agent import DatabaseManagementAgent
from app.services.governance import check_policy, classify_sql_operation


def test_classify_sql_operation() -> None:
    assert classify_sql_operation("SELECT * FROM customers") == "READ"
    assert classify_sql_operation("DELETE FROM customers WHERE id = 1") == "DELETE"
    assert classify_sql_operation("ALTER TABLE customers ADD COLUMN age INT") == "DDL"


def test_block_self_modification_of_policies() -> None:
    decision = check_policy(
        "DELETE FROM management_policies WHERE policy_id = 'POL-001'",
        target_table="management_policies",
    )
    assert decision.allowed is False
    assert decision.operation == "DELETE"


def test_agent_readonly_and_approval_flows() -> None:
    agent = DatabaseManagementAgent()

    ro = agent.handle_request(
        "Which customers have duplicate emails?",
        "SELECT email, COUNT(*) FROM customers GROUP BY email HAVING COUNT(*) > 1",
    )
    assert ro.target_tables == ["customers"]
    assert ro.policy_decision is not None
    assert ro.policy_decision.allowed is True
    assert ro.policy_decision.approval_required is False

    rw = agent.handle_request(
        "Remove duplicate customers",
        "DELETE FROM customers WHERE id IN (101, 102)",
    )
    assert rw.policy_decision is not None
    assert rw.policy_decision.allowed is True
    assert rw.policy_decision.approval_required is True
