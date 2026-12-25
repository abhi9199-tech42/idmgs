import hashlib
import json
import re
from typing import Any

try:
    import sqlglot
    from sqlglot import exp
except ImportError:  # pragma: no cover - fallback when sqlglot is not installed
    sqlglot = None
    exp = None


def compute_hash(payload: dict[str, Any], previous_hash: str | None = None) -> str:
    """Compute a deterministic SHA-256 hash chained with previous_hash."""
    canonical = json.dumps({"payload": payload, "previous_hash": previous_hash}, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def mask_sensitive_fields(
    changed_fields: dict[str, dict[str, Any]], sensitive_columns: set[str]
) -> dict[str, dict[str, Any]]:
    """Mask old/new values for sensitive columns before storing in audit_events."""
    masked: dict[str, dict[str, Any]] = {}
    for col, diff in changed_fields.items():
        if col in sensitive_columns:
            masked[col] = {"old": "***MASKED***", "new": "***MASKED***"}
        else:
            masked[col] = diff
    return masked


def extract_table_lineage(sql: str, dialect: str = "postgres") -> list[str]:
    """Parse SQL using SQLGlot (with regex fallback) and return unique source table names."""
    if sqlglot is not None and exp is not None:
        parsed = sqlglot.parse_one(sql, read=dialect)
        tables = {table.name for table in parsed.find_all(exp.Table) if table.name}
        return sorted(tables)

    matches = re.findall(r"(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)", sql, flags=re.IGNORECASE)
    return sorted(set(matches))
