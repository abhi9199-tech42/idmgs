from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AuditEvent(Base):
    """Layer 2 append-only, hash-chained audit event."""

    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    database_id: Mapped[int] = mapped_column(ForeignKey("managed_databases.id", ondelete="CASCADE"))
    table_name: Mapped[str] = mapped_column(String(128), nullable=False)
    record_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    operation: Mapped[str] = mapped_column(String(32), nullable=False)  # INSERT, UPDATE, DELETE, DDL
    changed_fields: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON string
    actor: Mapped[str] = mapped_column(String(128), nullable=False)
    transaction_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    previous_event_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    event_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class DataLineage(Base):
    """Table/column provenance and downstream dependency edges."""

    __tablename__ = "data_lineage"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    database_id: Mapped[int] = mapped_column(ForeignKey("managed_databases.id", ondelete="CASCADE"))
    source_entity: Mapped[str] = mapped_column(String(256), nullable=False)
    target_entity: Mapped[str] = mapped_column(String(256), nullable=False)
    transformation: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class DecisionTrace(Base):
    """Explainable, tamper-evident trace for every important database operation."""

    __tablename__ = "decision_traces"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    decision_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    operation: Mapped[str] = mapped_column(String(64), nullable=False)
    target_table: Mapped[str] = mapped_column(String(128), nullable=False)
    records_detected: Mapped[int] = mapped_column(Integer, default=0)
    records_to_preserve: Mapped[int] = mapped_column(Integer, default=0)
    records_proposed_for_removal: Mapped[int] = mapped_column(Integer, default=0)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    dependencies_checked: Mapped[bool] = mapped_column(Boolean, default=False)
    impact_analysis: Mapped[str] = mapped_column(String(64), default="pending")
    approval_status: Mapped[str] = mapped_column(String(32), default="pending")
    execution_status: Mapped[str] = mapped_column(String(32), default="not_executed")
    previous_decision: Mapped[str | None] = mapped_column(String(64), nullable=True)
    trace_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
