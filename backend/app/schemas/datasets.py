from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DatasetSummary(BaseModel):
    name: str
    label: str
    count: int


class HealthResponse(BaseModel):
    status: str
    service: str


class IngestRequest(BaseModel):
    records: list[dict]
    source: str = "api"
    idempotency_key: str | None = None


class ReplayRequest(BaseModel):
    records: list[dict] | None = None


class BenchmarkRequest(BaseModel):
    records_per_dataset: int = Field(default=100, ge=1, le=5000)


class BatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    dataset_name: str
    source: str
    status: str
    records_received: int
    inserted_count: int
    updated_count: int
    duplicate_count: int
    rejected_count: int
    attempt: int
    replay_of: UUID | None
    error_message: str | None
    started_at: datetime
    completed_at: datetime | None


class IncidentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    batch_id: UUID | None
    dataset_name: str
    category: str
    record_id: UUID | None
    severity: str
    message: str
    created_at: datetime


class BenchmarkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    records_per_dataset: int
    total_records: int
    elapsed_ms: float
    records_per_second: float
    dataset_results: dict
    created_at: datetime


class DashboardMetrics(BaseModel):
    datasets: list[DatasetSummary]
    total_records: int
    total_batches: int
    successful_batches: int
    failed_batches: int
    open_incidents: int
    recent_batches: list[BatchResponse]
    incidents: list[IncidentResponse]
    benchmarks: list[BenchmarkResponse]

