from time import perf_counter
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models import BenchmarkRun
from app.services.demo import DATASETS, build_synthetic_records
from app.services.ingestion import ingest_records


def run_benchmark(db: Session, records_per_dataset: int) -> BenchmarkRun:
    token = f"benchmark-{uuid4().hex}"
    results = {}
    started = perf_counter()
    total = 0
    for dataset in DATASETS:
        records = build_synthetic_records(dataset, records_per_dataset, token)
        batch = ingest_records(db, dataset, records, source="measured-benchmark")
        results[dataset] = {
            "received": batch.records_received,
            "inserted": batch.inserted_count,
            "updated": batch.updated_count,
            "duplicates": batch.duplicate_count,
            "rejected": batch.rejected_count,
            "status": batch.status,
        }
        total += batch.records_received
    elapsed_ms = (perf_counter() - started) * 1000
    benchmark = BenchmarkRun(
        records_per_dataset=records_per_dataset,
        total_records=total,
        elapsed_ms=elapsed_ms,
        records_per_second=total / max(elapsed_ms / 1000, 0.000001),
        dataset_results=results,
    )
    db.add(benchmark)
    db.commit()
    db.refresh(benchmark)
    return benchmark
