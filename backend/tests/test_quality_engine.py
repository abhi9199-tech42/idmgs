from typing import Any

from app.adapters.base import DatabaseAdapter, DiscoveredSchema
from app.services.quality_engine import QualityEngine


class MockAdapter(DatabaseAdapter):
    """In-memory mock adapter for unit testing QualityEngine."""

    def __init__(self, responses: list[list[dict[str, Any]]]) -> None:
        super().__init__("mock://localhost/test")
        self._responses = list(responses)

    def test_connection(self) -> bool:
        return True

    def discover_schema(self, schema_name: str = "public") -> DiscoveredSchema:
        return DiscoveredSchema(schema_name=schema_name)

    def execute_readonly(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        return self._responses.pop(0)


def test_detect_duplicates() -> None:
    adapter = MockAdapter([
        [{"cnt": 100}],
        [{"email": "a@example.com", "dup_cnt": 3}, {"email": "b@example.com", "dup_cnt": 2}],
    ])
    engine = QualityEngine(adapter)
    outcome = engine.detect_duplicates("customers", ["email"])
    assert outcome.dimension == "uniqueness"
    assert outcome.total_records == 100
    assert outcome.failing_records == 3  # (3-1) + (2-1)
    assert outcome.score == 0.97


def test_detect_orphaned_fks() -> None:
    adapter = MockAdapter([
        [{"cnt": 50}],
        [{"cnt": 5}],
    ])
    engine = QualityEngine(adapter)
    outcome = engine.detect_orphaned_fks("orders", "customer_id", "customers", "id")
    assert outcome.dimension == "consistency"
    assert outcome.failing_records == 5
    assert outcome.score == 0.9


def test_validate_nulls() -> None:
    adapter = MockAdapter([
        [{"cnt": 200}],
        [{"cnt": 10}],
    ])
    engine = QualityEngine(adapter)
    outcome = engine.validate_nulls("customers", "email")
    assert outcome.dimension == "completeness"
    assert outcome.failing_records == 10
    assert outcome.score == 0.95
