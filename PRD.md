# Product Requirements Document (PRD): Intelligent Database Management & Governance System (IDMGS)

## 1. Objective
Develop an AI-powered database management and governance system that understands database structures, monitors data quality, tracks historical changes, identifies performance issues, manages database operations, and provides explainable, auditable execution.

The system must support multiple relational database engines (starting with PostgreSQL, followed by MySQL and others) through a modular connector/adapter architecture.

> **Architectural Principle:** Keep management metadata and audit stores **separate** from the target databases being managed. The agent must never be able to erase its own audit evidence by modifying the target database.

---

## 2. Core Five-Layer Architecture

### Layer 0 — Governance & Policy Memory
Defines what the database management agent is allowed to do.
- **Responsibilities:** Database access boundaries, sensitive table/column classification, read/insert/update/delete permissions, human approval requirements, retention policies, and backup/recovery policies.
- **Example Policy Schema:**
  ```json
  {
    "policy_id": "POL-001",
    "database_id": "DB-001",
    "operation": "DELETE",
    "scope": "customer_records",
    "approval_required": true,
    "retention_days": 365,
    "status": "active",
    "version": 2
  }
  ```
- **Write Policy:** Only authorized administrators can modify core policies. The agent cannot grant itself additional permissions.

### Layer 1 — Database Semantic Core
The system's understanding of the current database structure and meaning.
- **Responsibilities:** Databases, schemas, tables, columns, data types, constraints, primary/foreign keys, indexes, relationships, table descriptions, data ownership, sensitive fields, and business meanings.
- **Example Metadata Schema:**
  ```json
  {
    "database": "company_db",
    "schema": "public",
    "entity": "customers",
    "field": "email",
    "data_type": "varchar",
    "nullable": false,
    "unique": true,
    "classification": "personal_data",
    "last_verified_at": "2026-12-21",
    "schema_version": 5
  }
  ```
- **Write Policy:** Discover actual schema from the live connected database, compare with stored metadata, update changed definitions, preserve previous schema versions, and flag unexpected schema drift. Never treat cached metadata as more authoritative than the live database.

### Layer 2 — Data History & Lineage
The historical memory of the database—what happened, where data came from, and how it changed.
- **Responsibilities:** Record-level changes, schema changes, data imports/exports, transformations, migration history, access/admin events, and downstream data lineage.
- **Example Audit Event:**
  ```json
  {
    "event_id": "EVT-1001",
    "database": "company_db",
    "table": "customers",
    "record_id": "CUST-102",
    "operation": "UPDATE",
    "changed_fields": {
      "email": { "old": "old@example.com", "new": "new@example.com" }
    },
    "actor": "admin_01",
    "timestamp": "2026-12-21T10:30:00Z",
    "transaction_id": "TXN-5001",
    "reason": "Customer information correction"
  }
  ```
- **Write Policy:** Append-only audit events; preserve old/new values where policy permits (masking sensitive values when required); record actor, operation, and transaction/migration IDs; apply configurable retention and archival policies.

### Layer 3 — Procedural Database Memory
Stores reusable, version-controlled database management routines.
- **Examples:** Duplicate customer detection, orphaned foreign-key checks, required column validation, missing index identification, storage growth checks, record archival, backup verification, integrity checks, and slow query optimization.
- **Example Routine Schema:**
  ```json
  {
    "routine_id": "ROUTINE-001",
    "name": "Duplicate Customer Detection",
    "trigger": "scheduled_quality_check",
    "target": "customers",
    "instruction": "Identify duplicate customer records",
    "execution_mode": "read_only",
    "version": 1,
    "status": "active"
  }
  ```
- **Write Policy:** Maintain one active version per routine; archive old versions; track success/failure rates; require approval before modifying production routines; never automatically convert a suggested query into a destructive operation.

### Layer 4 — Working & Transaction Memory
Temporary memory for an in-flight database operation.
- **Lifecycle:** Identify issue → retrieve schema & relationships → generate proposed SQL → preview affected records & downstream impact → request approval → execute within a database transaction → verify result → record outcome in Layer 2.
- **Crucial Rule:** Working memory is only the agent's temporary context; it must never substitute for database transaction isolation, constraints, or rollback.

---

## 3. Intelligent Database Agent Capabilities
1. **Data Quality Intelligence:** Detect duplicate records, missing values, invalid formats, inconsistent relationships, and suspicious data.
2. **Schema Intelligence:** Understand table structures, relationships, dependencies, constraints, and schema drift.
3. **Performance Intelligence:** Detect slow queries, missing indexes, expensive joins, and inefficient operations.
4. **Security Intelligence:** Monitor unusual access, excessive permissions, sensitive data exposure, and unauthorized changes.
5. **Recovery Intelligence:** Track backups, validate recovery procedures, and assist in investigating accidental changes.
6. **Natural Language Database Management:** Translate natural-language questions into explainable, permission-checked database operations.

---

## 4. Database Decision Traceability
Every important database operation must generate an append-only, tamper-evident decision trace (with cryptographic hash chaining where required):
```json
{
  "decision_id": "DEC-5001",
  "operation": "remove_duplicates",
  "target_table": "customers",
  "records_detected": 150,
  "records_to_preserve": 75,
  "records_proposed_for_removal": 75,
  "reason": "Duplicate email and customer identity",
  "dependencies_checked": true,
  "impact_analysis": "completed",
  "approval_status": "pending",
  "execution_status": "not_executed",
  "previous_decision": "DEC-5000"
}
```
Post-execution, the trace records: approver, affected records, executed SQL, transaction ID, execution outcome, verification result, and whether rollback was required.

---

## 5. Safe Execution Requirements
- Default to read-only access during discovery and analysis.
- Use parameterized SQL for all operations.
- Never execute unapproved destructive operations.
- Require explicit human approval for high-risk schema and data changes.
- Validate proposed operations (dry-run & impact prediction) before execution.
- Use database transactions with statement timeouts and resource limits.
- Verify results after execution and preserve sufficient recovery information.
- Prevent the AI agent from modifying its own governance permissions.

---

## 6. Management Platform Database Schema
Dedicated metadata tables in the management PostgreSQL instance:
- `managed_databases` — Registered database connections
- `database_schemas` — Schema metadata and versions
- `database_tables` — Table definitions
- `database_columns` — Column definitions
- `database_relationships` — Foreign keys and dependencies
- `data_quality_rules` — Validation rules
- `quality_results` — Validation results
- `audit_events` — Historical changes
- `data_lineage` — Data origin and dependencies
- `management_policies` — Permissions and restrictions
- `maintenance_routines` — Reusable procedures
- `operation_proposals` — Proposed database changes
- `operation_approvals` — Approval records
- `decision_traces` — Explainable execution history
- `backup_records` — Backup and recovery metadata

---

## 7. Success Criteria & Metrics
Measure completeness, accuracy, uniqueness, consistency, and freshness independently:
- **Data Quality & Duplicate Precision/Recall**
- **Referential Integrity Violations**
- **Schema Drift Detection Accuracy**
- **Query Performance & Optimization Effectiveness**
- **Audit & Lineage Coverage**
- **Unauthorized Operation Prevention Rate**
- **Recovery & Verification Success**
- **False-Positive Rate & Execution Overhead**

---

## 8. Strategic Direction
Build IDMGS as a standalone database management engine first, then integrate it with the **Intelligent Tiered Memory** AI platform as a specialized subsystem sharing an audit framework, controlled memory retrieval, decision traceability, and permission management.
