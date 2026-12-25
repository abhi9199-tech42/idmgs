from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.adapters.base import (
    DatabaseAdapter,
    DiscoveredColumn,
    DiscoveredRelationship,
    DiscoveredSchema,
    DiscoveredTable,
)
from app.core.config import settings


class PostgreSQLAdapter(DatabaseAdapter):
    """PostgreSQL implementation of the modular DatabaseAdapter."""

    def test_connection(self) -> bool:
        with psycopg.connect(self.connection_uri, connect_timeout=5) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                return cur.fetchone() == (1,)

    def discover_schema(self, schema_name: str = "public") -> DiscoveredSchema:
        result = DiscoveredSchema(schema_name=schema_name)

        with psycopg.connect(self.connection_uri, row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT c.table_name, c.column_name, c.data_type,
                           (c.is_nullable = 'YES') AS is_nullable
                    FROM information_schema.columns c
                    JOIN information_schema.tables t
                      ON c.table_schema = t.table_schema AND c.table_name = t.table_name
                    WHERE c.table_schema = %s AND t.table_type = 'BASE TABLE'
                    ORDER BY c.table_name, c.ordinal_position
                    """,
                    (schema_name,),
                )
                tables_map: dict[str, DiscoveredTable] = {}
                for row in cur.fetchall():
                    tname = row["table_name"]
                    if tname not in tables_map:
                        tables_map[tname] = DiscoveredTable(schema_name=schema_name, table_name=tname)
                    tables_map[tname].columns.append(
                        DiscoveredColumn(
                            name=row["column_name"],
                            data_type=row["data_type"],
                            is_nullable=bool(row["is_nullable"]),
                        )
                    )
                result.tables = list(tables_map.values())

                cur.execute(
                    """
                    SELECT
                        tc.constraint_name,
                        kcu.table_name AS source_table,
                        kcu.column_name AS source_column,
                        ccu.table_name AS target_table,
                        ccu.column_name AS target_column
                    FROM information_schema.table_constraints AS tc
                    JOIN information_schema.key_column_usage AS kcu
                      ON tc.constraint_name = kcu.constraint_name
                     AND tc.table_schema = kcu.table_schema
                    JOIN information_schema.constraint_column_usage AS ccu
                      ON ccu.constraint_name = tc.constraint_name
                     AND ccu.table_schema = tc.table_schema
                    WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_schema = %s
                    """,
                    (schema_name,),
                )
                for row in cur.fetchall():
                    result.relationships.append(
                        DiscoveredRelationship(
                            source_table=row["source_table"],
                            source_column=row["source_column"],
                            target_table=row["target_table"],
                            target_column=row["target_column"],
                            constraint_name=row["constraint_name"],
                        )
                    )

        return result

    def execute_readonly(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        with psycopg.connect(self.connection_uri, row_factory=dict_row) as conn:
            conn.read_only = True
            with conn.cursor() as cur:
                cur.execute(f"SET LOCAL statement_timeout = {int(settings.DEFAULT_STATEMENT_TIMEOUT_MS)}")
                cur.execute(sql, params or {})
                return list(cur.fetchall())
