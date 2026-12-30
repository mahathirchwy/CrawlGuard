from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import BenchmarkRun, IngestionBatch, ValidationIncident
from app.services.summaries import get_dataset_summary


def get_dashboard_metrics(db: Session) -> dict:
    datasets = get_dataset_summary(db)
    day_ago = datetime.now(timezone.utc) - timedelta(days=1)
    recent_batches = list(db.scalars(select(IngestionBatch).order_by(IngestionBatch.started_at.desc()).limit(10)))
    incidents = list(db.scalars(select(ValidationIncident).where(ValidationIncident.resolved_at.is_(None)).order_by(ValidationIncident.created_at.desc()).limit(12)))
    benchmarks = list(db.scalars(select(BenchmarkRun).order_by(BenchmarkRun.created_at.desc()).limit(5)))
    total_batches = db.scalar(select(func.count(IngestionBatch.id))) or 0
    successful = db.scalar(select(func.count(IngestionBatch.id)).where(
        IngestionBatch.started_at >= day_ago, IngestionBatch.status == "completed"
    )) or 0
    failed = db.scalar(select(func.count(IngestionBatch.id)).where(
        IngestionBatch.status.in_(("failed", "partial"))
    )) or 0
    return {
        "datasets": datasets,
        "total_records": sum(row["count"] for row in datasets),
        "total_batches": total_batches,
        "successful_batches": successful,
        "failed_batches": failed,
        "open_incidents": db.scalar(select(func.count(ValidationIncident.id)).where(ValidationIncident.resolved_at.is_(None))) or 0,
        "recent_batches": recent_batches,
        "incidents": incidents,
        "benchmarks": benchmarks,
    }
