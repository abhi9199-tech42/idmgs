from dataclasses import dataclass

from app.adapters.base import DatabaseAdapter


@dataclass
class QualityCheckOutcome:
    dimension: str
    table_name: str
    total_records: int
    failing_records: int
    score: float
    details: str


class QualityEngine:
    """Executes read-only data quality routines via a DatabaseAdapter."""

    def __init__(self, adapter: DatabaseAdapter) -> None:
        self.adapter = adapter

    def detect_duplicates(self, table_name: str, key_columns: list[str]) -> QualityCheckOutcome:
        """Identify duplicate records based on key_columns (uniqueness dimension)."""
        cols = ", ".join(key_columns)
        total_rows = self.adapter.execute_readonly(f"SELECT COUNT(*) AS cnt FROM {table_name}")
        total = int(total_rows[0]["cnt"]) if total_rows else 0

        dup_rows = self.adapter.execute_readonly(
            f"SELECT {cols}, COUNT(*) AS dup_cnt FROM {table_name} GROUP BY {cols} HAVING COUNT(*) > 1"
        )
        failing = sum(int(r["dup_cnt"]) - 1 for r in dup_rows)
        score = 1.0 if total == 0 else max(0.0, (total - failing) / total)
        return QualityCheckOutcome(
            dimension="uniqueness",
            table_name=table_name,
            total_records=total,
            failing_records=failing,
            score=round(score, 4),
            details=f"Found {len(dup_rows)} duplicate key groups ({failing} extra records) on ({cols}).",
        )

    def detect_orphaned_fks(
        self, child_table: str, child_col: str, parent_table: str, parent_col: str
    ) -> QualityCheckOutcome:
        """Identify orphaned foreign-key references (consistency dimension)."""
        total_rows = self.adapter.execute_readonly(f"SELECT COUNT(*) AS cnt FROM {child_table}")
        total = int(total_rows[0]["cnt"]) if total_rows else 0

        orphan_rows = self.adapter.execute_readonly(
            f"""
            SELECT COUNT(*) AS cnt
            FROM {child_table} c
            LEFT JOIN {parent_table} p ON c.{child_col} = p.{parent_col}
            WHERE c.{child_col} IS NOT NULL AND p.{parent_col} IS NULL
            """
        )
        failing = int(orphan_rows[0]["cnt"]) if orphan_rows else 0
        score = 1.0 if total == 0 else max(0.0, (total - failing) / total)
        return QualityCheckOutcome(
            dimension="consistency",
            table_name=child_table,
            total_records=total,
            failing_records=failing,
            score=round(score, 4),
            details=f"Found {failing} orphaned {child_table}.{child_col} -> {parent_table}.{parent_col} references.",
        )

    def validate_nulls(self, table_name: str, column_name: str) -> QualityCheckOutcome:
        """Check for unexpected NULL values in a required column (completeness dimension)."""
        total_rows = self.adapter.execute_readonly(f"SELECT COUNT(*) AS cnt FROM {table_name}")
        total = int(total_rows[0]["cnt"]) if total_rows else 0

        null_rows = self.adapter.execute_readonly(
            f"SELECT COUNT(*) AS cnt FROM {table_name} WHERE {column_name} IS NULL"
        )
        failing = int(null_rows[0]["cnt"]) if null_rows else 0
        score = 1.0 if total == 0 else max(0.0, (total - failing) / total)
        return QualityCheckOutcome(
            dimension="completeness",
            table_name=table_name,
            total_records=total,
            failing_records=failing,
            score=round(score, 4),
            details=f"Found {failing} NULL values in {table_name}.{column_name}.",
        )
