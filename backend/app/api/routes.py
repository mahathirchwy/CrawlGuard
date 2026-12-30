from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models import IngestionBatch, RecordVersion, ValidationIncident
from app.schemas.datasets import (
    BatchResponse,
    BenchmarkRequest,
    BenchmarkResponse,
    DashboardMetrics,
    DatasetSummary,
    HealthResponse,
    IncidentResponse,
    IngestRequest,
    ReplayRequest,
)
from app.services.benchmarks import run_benchmark
from app.services.demo import recover_guided_demo, run_guided_demo
from app.services.demo import repair_batch as replay_batch
from app.services.ingestion import DATASET_SPECS, ingest_records
from app.services.metrics import get_dashboard_metrics
from app.services.summaries import get_dataset_summary

router = APIRouter(prefix="/api/v1")


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health(db: Session = Depends(get_db)) -> HealthResponse:
    db.execute(text("SELECT 1"))
    return HealthResponse(status="ok", service=get_settings().app_name)


@router.get("/datasets/summary", response_model=list[DatasetSummary], tags=["datasets"])
def dataset_summary(db: Session = Depends(get_db)) -> list[dict[str, str | int]]:
    return get_dataset_summary(db)


@router.get("/dashboard/metrics", response_model=DashboardMetrics, tags=["dashboard"])
def dashboard_metrics(db: Session = Depends(get_db)) -> dict:
    return get_dashboard_metrics(db)


@router.post("/datasets/{dataset_name}/ingest", response_model=BatchResponse, tags=["ingestion"])
def ingest(dataset_name: str, request: IngestRequest, db: Session = Depends(get_db)) -> IngestionBatch:
    try:
        return ingest_records(db, dataset_name, request.records, source=request.source,
                              idempotency_key=request.idempotency_key)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/ingestion/batches", response_model=list[BatchResponse], tags=["ingestion"])
def list_batches(db: Session = Depends(get_db)) -> list[IngestionBatch]:
    return list(db.scalars(select(IngestionBatch).order_by(IngestionBatch.started_at.desc()).limit(100)))


@router.post("/ingestion/batches/{batch_id}/replay", response_model=BatchResponse, tags=["ingestion"])
def replay(batch_id: UUID, request: ReplayRequest | None = None, db: Session = Depends(get_db)) -> IngestionBatch:
    try:
        return replay_batch(db, batch_id, request.records if request else None)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/incidents", response_model=list[IncidentResponse], tags=["quality"])
def list_incidents(open_only: bool = True, db: Session = Depends(get_db)) -> list[ValidationIncident]:
    query = select(ValidationIncident).order_by(ValidationIncident.created_at.desc()).limit(100)
    if open_only:
        query = query.where(ValidationIncident.resolved_at.is_(None))
    return list(db.scalars(query))


@router.get("/records/{dataset_name}/{record_id}/history", tags=["quality"])
def record_history(dataset_name: str, record_id: UUID, db: Session = Depends(get_db)) -> list[dict]:
    if dataset_name not in DATASET_SPECS:
        raise HTTPException(status_code=404, detail="Unknown dataset.")
    versions = db.scalars(select(RecordVersion).where(
        RecordVersion.dataset_name == dataset_name, RecordVersion.record_id == record_id
    ).order_by(RecordVersion.version.asc()))
    return [
        {"version": row.version, "change_type": row.change_type, "before": row.before_snapshot,
         "after": row.snapshot, "batch_id": row.batch_id, "created_at": row.created_at}
        for row in versions
    ]


@router.post("/demo/run", tags=["guided demo"])
def demo_run(db: Session = Depends(get_db)) -> dict:
    result = run_guided_demo(db)
    return {"batches": [BatchResponse.model_validate(batch) for batch in result["batches"]],
            "defect_batch_id": result["defect_batch"].id}


@router.post("/demo/recover", response_model=BatchResponse, tags=["guided demo"])
def demo_recover(db: Session = Depends(get_db)) -> IngestionBatch:
    try:
        return recover_guided_demo(db)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.post("/benchmarks/run", response_model=BenchmarkResponse, tags=["benchmarks"])
def benchmark(request: BenchmarkRequest, db: Session = Depends(get_db)) -> BenchmarkResponse:
    return BenchmarkResponse.model_validate(run_benchmark(db, request.records_per_dataset))
