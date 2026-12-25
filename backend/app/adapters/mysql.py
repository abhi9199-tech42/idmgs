from typing import Any

from app.adapters.base import DatabaseAdapter, DiscoveredSchema


class MySQLAdapter(DatabaseAdapter):
    """MySQL implementation of the modular DatabaseAdapter."""

    def test_connection(self) -> bool:
        raise NotImplementedError("Install mysql-connector-python or pymysql to connect to live MySQL.")

    def discover_schema(self, schema_name: str = "public") -> DiscoveredSchema:
        raise NotImplementedError("Install mysql-connector-python or pymysql to discover live MySQL schema.")

    def execute_readonly(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        raise NotImplementedError("Install mysql-connector-python or pymysql to query live MySQL.")
