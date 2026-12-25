from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ManagedDatabase(Base):
    """Registered external database connection."""

    __tablename__ = "managed_databases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    engine: Mapped[str] = mapped_column(String(32), nullable=False)  # e.g. postgresql, mysql
    connection_uri: Mapped[str] = mapped_column(Text, nullable=False)
    environment: Mapped[str] = mapped_column(String(32), default="development")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    schemas: Mapped[list["DatabaseSchema"]] = relationship(back_populates="database", cascade="all, delete-orphan")


class DatabaseSchema(Base):
    """Versioned schema metadata for a managed database."""

    __tablename__ = "database_schemas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    database_id: Mapped[int] = mapped_column(ForeignKey("managed_databases.id", ondelete="CASCADE"))
    schema_name: Mapped[str] = mapped_column(String(128), nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, default=1)
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    database: Mapped["ManagedDatabase"] = relationship(back_populates="schemas")
    tables: Mapped[list["DatabaseTable"]] = relationship(back_populates="schema", cascade="all, delete-orphan")


class DatabaseTable(Base):
    """Table definition discovered in a schema."""

    __tablename__ = "database_tables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    schema_id: Mapped[int] = mapped_column(ForeignKey("database_schemas.id", ondelete="CASCADE"))
    table_name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner: Mapped[str | None] = mapped_column(String(128), nullable=True)
    row_estimate: Mapped[int | None] = mapped_column(Integer, nullable=True)

    schema: Mapped["DatabaseSchema"] = relationship(back_populates="tables")
    columns: Mapped[list["DatabaseColumn"]] = relationship(back_populates="table", cascade="all, delete-orphan")


class DatabaseColumn(Base):
    """Column definition and semantic classification."""

    __tablename__ = "database_columns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    table_id: Mapped[int] = mapped_column(ForeignKey("database_tables.id", ondelete="CASCADE"))
    column_name: Mapped[str] = mapped_column(String(128), nullable=False)
    data_type: Mapped[str] = mapped_column(String(64), nullable=False)
    is_nullable: Mapped[bool] = mapped_column(Boolean, default=True)
    is_primary_key: Mapped[bool] = mapped_column(Boolean, default=False)
    is_unique: Mapped[bool] = mapped_column(Boolean, default=False)
    classification: Mapped[str | None] = mapped_column(String(64), nullable=True)  # e.g. personal_data
    business_meaning: Mapped[str | None] = mapped_column(Text, nullable=True)

    table: Mapped["DatabaseTable"] = relationship(back_populates="columns")


class DatabaseRelationship(Base):
    """Foreign key and dependency relationships between tables."""

    __tablename__ = "database_relationships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    database_id: Mapped[int] = mapped_column(ForeignKey("managed_databases.id", ondelete="CASCADE"))
    source_table: Mapped[str] = mapped_column(String(256), nullable=False)
    source_column: Mapped[str] = mapped_column(String(128), nullable=False)
    target_table: Mapped[str] = mapped_column(String(256), nullable=False)
    target_column: Mapped[str] = mapped_column(String(128), nullable=False)
    constraint_name: Mapped[str | None] = mapped_column(String(128), nullable=True)


class ManagementPolicy(Base):
    """Layer 0 governance & permission rules."""

    __tablename__ = "management_policies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    database_id: Mapped[int] = mapped_column(ForeignKey("managed_databases.id", ondelete="CASCADE"))
    operation: Mapped[str] = mapped_column(String(32), nullable=False)  # READ, INSERT, UPDATE, DELETE, DDL
    scope: Mapped[str] = mapped_column(String(256), nullable=False)
    approval_required: Mapped[bool] = mapped_column(Boolean, default=True)
    retention_days: Mapped[int] = mapped_column(Integer, default=365)
    status: Mapped[str] = mapped_column(String(32), default="active")
    version: Mapped[int] = mapped_column(Integer, default=1)
