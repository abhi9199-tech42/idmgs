from app.services.audit_lineage import compute_hash, extract_table_lineage, mask_sensitive_fields


def test_hash_chaining_deterministic_and_sensitive() -> None:
    h1 = compute_hash({"event_id": "EVT-1", "op": "UPDATE"}, previous_hash=None)
    h2 = compute_hash({"event_id": "EVT-2", "op": "DELETE"}, previous_hash=h1)
    assert len(h1) == 64
    assert len(h2) == 64
    assert h1 != h2
    assert h2 == compute_hash({"event_id": "EVT-2", "op": "DELETE"}, previous_hash=h1)


def test_mask_sensitive_fields() -> None:
    changed = {
        "email": {"old": "a@example.com", "new": "b@example.com"},
        "status": {"old": "pending", "new": "active"},
    }
    masked = mask_sensitive_fields(changed, sensitive_columns={"email"})
    assert masked["email"] == {"old": "***MASKED***", "new": "***MASKED***"}
    assert masked["status"] == {"old": "pending", "new": "active"}


def test_extract_table_lineage() -> None:
    sql = """
    SELECT c.id, o.total
    FROM customers c
    JOIN customer_orders o ON c.id = o.customer_id
    """
    tables = extract_table_lineage(sql)
    assert tables == ["customer_orders", "customers"]
