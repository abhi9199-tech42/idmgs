# Intelligent Database Management & Governance System (IDMGS)

> **Core Idea:** A database should not just store data. It should understand what the data means, know when it changes, detect problems, preserve history, and explain every important operation.

IDMGS is an LTM-inspired, AI-powered database management and governance platform for PostgreSQL, MySQL, and other relational databases via modular engine adapters.

## Architecture Overview

IDMGS is built on a **5-Layer Architecture**:

- **Layer 0 — Governance & Policies:** Rules, permissions, retention, safety boundaries, and approval requirements.
- **Layer 1 — Database Semantic Core:** Live-discovered schema, metadata, relationships, data definitions, and business meanings.
- **Layer 2 — Data History & Lineage:** Record/schema changes, versions, provenance, audit events, and downstream lineage.
- **Layer 3 — Procedural Database Memory:** Versioned, reusable database management routines (duplicate detection, integrity checks, index analysis).
- **Layer 4 — Working & Transaction Memory:** Temporary operation context, SQL proposals, dry-run previews, impact predictions, and transaction state.

## Tech Stack

| Component | Technology |
| :--- | :--- |
| **Backend** | Python + FastAPI |
| **Agent Orchestration** | LangGraph |
| **Primary & Metadata DB** | PostgreSQL |
| **Semantic Retrieval** | `pgvector` |
| **SQL Parsing** | SQLGlot |
| **Schema Migrations** | Alembic |
| **Data Quality** | Great Expectations |
| **Monitoring** | Prometheus |
| **Dashboard** | React |
| **Background Jobs** | Celery |
| **Deployment** | Docker + GCP |

## Project Documentation

- [Product Requirements Document (PRD.md)](./PRD.md)
- [Step-by-Step Execution Plan (EXECUTION_PLAN.md)](./EXECUTION_PLAN.md)
