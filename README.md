# Intelligent Database Management & Governance System (IDMGS)

> **Core Idea:** A database should not just store data. It should understand what the data means, know when it changes, detect problems, preserve history, and explain every important operation.

**IDMGS** is an open-source, LTM-inspired, AI-powered database management and governance platform for **PostgreSQL**, **MySQL**, and **SQLite** via modular engine adapters. It runs locally on your own device (or in Docker/AWS) to monitor, analyze, and safely fix your databases without giving an AI agent unchecked destructive power.

---

## Architecture Diagram

```mermaid
flowchart TB
    User["User / DBA / App"] --> UI["React Control Plane (:5173)"]
    UI --> API["FastAPI Backend (:8000)"]

    subgraph IDMGS["5-Layer IDMGS Engine"]
        L0["Layer 0: Governance & Policies (RBAC, Read-Only Default, Approval Rules)"]
        L1["Layer 1: Database Semantic Core (Live Schema Discovery & Drift Detection)"]
        L2["Layer 2: Data History & Lineage (SQLGlot Lineage, Masking, SHA-256 Audit)"]
        L3["Layer 3: Procedural Memory (Duplicates, NULLs, Orphaned FK Routines)"]
        L4["Layer 4: Working & Transaction Memory (Dry-Run Previews & Decision Traces)"]
    end

    API --> L0
    L0 --> L1
    L1 --> L2
    L2 --> L3
    L3 --> L4

    L4 -->|"Modular Adapters"| TargetDB[("Target Databases: PostgreSQL / MySQL / SQLite")]
    L2 -->|"Isolated Audit Store"| MetaDB[("Management DB: PostgreSQL + pgvector")]
```

---

## Detailed 5-Layer Architecture

### Layer 0 — Governance & Policies
Defines strict safety boundaries for what the AI agent and users can do:
- **Read-only by default:** Discovery and analysis queries (`SELECT`, `EXPLAIN`) run without friction.
- **Human-in-the-loop approvals:** Write/destructive operations (`INSERT`, `UPDATE`, `DELETE`, `DDL`) require explicit approval from an `operator` or `admin`.
- **Self-modification protection:** The agent is strictly blocked from modifying `management_policies`.

### Layer 1 — Database Semantic Core
Maintains a live, versioned understanding of connected databases:
- Discovers tables, columns, data types, nullability, and foreign-key relationships directly from the live database (`information_schema`).
- Compares live metadata against stored snapshots to detect **schema drift**.

### Layer 2 — Data History & Lineage
Preserves tamper-evident provenance and auditability:
- **Lineage extraction:** Uses **SQLGlot** to parse SQL queries and map table-to-table dependencies.
- **Privacy masking:** Automatically masks sensitive fields (`***MASKED***`) before storing audit diffs.
- **Cryptographic hash chaining:** Chains `audit_events` and `decision_traces` using SHA-256 (`previous_event_hash` / `trace_hash`) in an isolated management store.

### Layer 3 — Procedural Database Memory
Stores reusable, versioned data quality routines:
- **Completeness:** Detects unexpected `NULL` values (`validate_nulls`).
- **Uniqueness:** Identifies duplicate records (`detect_duplicates`).
- **Consistency:** Finds orphaned foreign-key references (`detect_orphaned_fks`).

### Layer 4 — Working & Transaction Memory
Manages in-flight database operations safely:
1. Generates proposed SQL and runs a **read-only dry-run preview** (affected row count).
2. Creates a pending `DecisionTrace` record.
3. Waits for explicit human approval (`POST /api/executions/{decision_id}/approve`).
4. Records the final verified outcome in the hash-chained trace.

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service health check |
| `GET` | `/metrics` | Prometheus-compatible metrics (`idmgs_up`) |
| `POST` | `/api/apps` | Register a database & generate an `idmgs_...` API key |
| `GET` | `/api/apps` | List registered databases |
| `POST` | `/api/agent/query` | Run natural-language SQL through Layer 0 governance & lineage |
| `POST` | `/api/executions/{decision_id}/approve` | Approve or reject a pending operation (`operator`/`admin` role) |

Interactive Swagger documentation is available at `http://127.0.0.1:8000/docs`.

---

## Quick Start (Docker Compose)

```bash
# 1. Start PostgreSQL (pgvector), Redis, FastAPI Backend, and React Frontend
sudo docker compose up --build -d

# 2. Check running services
sudo docker compose ps
```

- **React Dashboard:** `http://127.0.0.1:5173/`
- **FastAPI Docs:** `http://127.0.0.1:8000/docs`

---

## Running Tests

```bash
cd backend
PYTHONPATH=. pytest -v
```

Includes unit tests, RBAC tests, limit/boundary tests (0-row & 100k-row tables), and a 15,000-row end-to-end stress test.

---

## Documentation
- [Product Requirements Document (PRD.md)](./PRD.md)
- [Step-by-Step Execution Plan (EXECUTION_PLAN.md)](./EXECUTION_PLAN.md)
