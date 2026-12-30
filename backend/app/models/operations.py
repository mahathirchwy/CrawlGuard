from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IngestionBatch(Base):
    __tablename__ = "ingestion_batches"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    dataset_name: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    source: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="pending", nullable=False)
    records_received: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ValidationIncident(Base):
    __tablename__ = "validation_incidents"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    batch_id: Mapped[UUID | None] = mapped_column(ForeignKey("ingestion_batches.id", ondelete="SET NULL"), index=True)
    dataset_name: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    severity: Mapped[str] = mapped_column(String(30), default="warning", nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RecordVersion(Base):
    __tablename__ = "record_versions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    dataset_name: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    record_id: Mapped[UUID] = mapped_column(index=True, nullable=False)
    batch_id: Mapped[UUID | None] = mapped_column(ForeignKey("ingestion_batches.id", ondelete="SET NULL"), index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
