# Step-by-Step Execution Plan: IDMGS

This plan breaks down the implementation of **IDMGS** into 6 sequential phases, with concrete deliverables and verification checkpoints.

---

## Phase 1 — Project Setup, Database Connection & Discovery
**Goal:** Establish the management platform foundation, separate metadata store, and live PostgreSQL schema discovery.

1. **Repository & Environment Setup**
   - Initialize Python + FastAPI backend (`backend/`), React frontend (`frontend/`), and Docker Compose (`docker-compose.yml`) with PostgreSQL + `pgvector`.
   - Configure Alembic for management database migrations.
2. **Management Database Schema (Core)**
   - Create initial Alembic migrations for `managed_databases`, `database_schemas`, `database_tables`, `database_columns`, `database_relationships`, and `management_policies`.
3. **Database Adapter Interface**
   - Design an abstract `DatabaseAdapter` base class (`connect`, `discover_schema`, `execute_readonly`, `execute_transaction`).
   - Implement `PostgreSQLAdapter` using `psycopg`/`asyncpg` and SQLGlot for SQL parsing.
4. **Layer 1 (Semantic Core) & Drift Detection**
   - Implement live schema discovery and comparison against stored metadata.
   - Version schema snapshots and flag unexpected schema drift.
- **Verification:** Connect to a sample PostgreSQL database, discover all tables/columns/FKs, store them in the management DB, and detect a simulated column addition/alteration as schema drift.

---

## Phase 2 — Data Quality Engine (Layer 3 & Quality Metrics)
**Goal:** Implement reusable quality routines and independent quality dimension scoring.

1. **Quality Tables & Routines**
   - Add migrations for `data_quality_rules`, `quality_results`, and `maintenance_routines`.
   - Integrate Great Expectations (or custom rule evaluators) for completeness, accuracy, uniqueness, consistency, and freshness.
2. **Core Quality Routines**
   - Implement `Duplicate Detection` (configurable key/fuzzy matching).
   - Implement `Orphaned Foreign Key Detection` and `Null/Format Validation`.
3. **Celery Background Jobs**
   - Set up Celery + Redis/broker for scheduled quality checks.
- **Verification:** Run scheduled quality routines against seeded dirty data; verify duplicate counts, orphaned FKs, and per-dimension quality scores are recorded in `quality_results`.

---

## Phase 3 — Audit, History & Data Lineage (Layer 2)
**Goal:** Build append-only, tamper-evident audit logging and dependency/impact analysis.

1. **Audit & Lineage Tables**
   - Add migrations for `audit_events`, `data_lineage`, and `decision_traces`.
   - Implement cryptographic hash chaining (`previous_decision` / `previous_event_hash`) on `decision_traces` and `audit_events`.
2. **Lineage Graph & Impact Analysis**
   - Parse SQL views/queries with SQLGlot to build table-to-table and column-to-column lineage in `data_lineage`.
   - Implement an impact-analysis endpoint: given a target table/column, return all downstream tables/reports affected.
3. **Privacy & Retention**
   - Implement field-level masking for sensitive columns (`personal_data`, etc.) in audit logs and configurable retention policies.
- **Verification:** Simulate a schema/data change and verify the lineage graph identifies downstream impacts and appends a hash-chained `audit_events` record.

---

## Phase 4 — AI Management Agent (LangGraph + Natural Language)
**Goal:** Enable natural-language database queries, SQL generation, explanation, and read-only analysis.

1. **Semantic Retrieval (`pgvector`)**
   - Embed table/column descriptions and business meanings into `pgvector` for context-aware retrieval.
2. **LangGraph Agent Workflow**
   - Build the agent state machine: `User Request` → `Schema & Policy Retrieval` → `SQL Generation (SQLGlot validated)` → `Explanation & Impact Summary`.
3. **Governance Enforcement (Layer 0)**
   - Enforce read-only default, block self-modification of `management_policies`, and classify operations by risk level.
- **Verification:** Ask natural-language questions (e.g., *"Which customers have duplicate emails?"*) and verify the agent generates valid, parameterized, read-only SQL with an accurate explanation.

---

## Phase 5 — Safe Execution Engine & Decision Traceability (Layer 4)
**Goal:** Support controlled, human-approved write/destructive operations with dry runs, transactions, and verification.

1. **Proposal & Approval Workflow**
   - Add migrations for `operation_proposals` and `operation_approvals`.
   - Implement dry-run preview (affected row counts, sample rows, downstream impact) before requesting human approval.
2. **Transactional Execution & Verification**
   - Execute approved SQL inside explicit transactions with statement timeouts.
   - Run post-execution verification checks; trigger rollback on verification failure.
   - Write complete `decision_traces` linking proposal, approver, SQL, transaction ID, and outcome.
- **Verification:** Propose a duplicate-removal operation, inspect the dry-run preview, approve it, verify transactional execution, and confirm the full `decision_traces` chain is recorded.

---

## Phase 6 — Intelligent Optimization, Monitoring & Dashboard
**Goal:** Add performance/security/recovery intelligence, Prometheus metrics, and the React UI.

1. **Performance, Security & Recovery Intelligence**
   - Slow query & missing index analyzer; unusual access/permission monitor; `backup_records` tracking and verification.
2. **Observability & React Dashboard**
   - Expose Prometheus metrics (query latency, quality scores, audit coverage).
   - Build React dashboard for schema explorer, quality scores, lineage graph, pending approvals, and decision traces.
3. **Additional Engine Adapters**
   - Implement `MySQLAdapter` using the `DatabaseAdapter` interface.
- **Verification:** End-to-end test across PostgreSQL and MySQL adapters, dashboard approval flow, and Prometheus metric scraping.
