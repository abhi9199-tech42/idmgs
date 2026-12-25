from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class DiscoveredColumn:
    name: str
    data_type: str
    is_nullable: bool
    is_primary_key: bool = False
    is_unique: bool = False


@dataclass
class DiscoveredTable:
    schema_name: str
    table_name: str
    columns: list[DiscoveredColumn] = field(default_factory=list)


@dataclass
class DiscoveredRelationship:
    source_table: str
    source_column: str
    target_table: str
    target_column: str
    constraint_name: str | None = None


@dataclass
class DiscoveredSchema:
    schema_name: str
    tables: list[DiscoveredTable] = field(default_factory=list)
    relationships: list[DiscoveredRelationship] = field(default_factory=list)


class DatabaseAdapter(ABC):
    """Modular connector interface for relational database engines."""

    def __init__(self, connection_uri: str) -> None:
        self.connection_uri = connection_uri

    @abstractmethod
    def test_connection(self) -> bool:
        """Verify connectivity to the target database."""

    @abstractmethod
    def discover_schema(self, schema_name: str = "public") -> DiscoveredSchema:
        """Inspect live database metadata (tables, columns, keys, relationships)."""

    @abstractmethod
    def execute_readonly(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Execute a read-only parameterized query with statement timeout."""
