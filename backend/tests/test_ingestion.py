from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

from app.models import Company, IngestionBatch, RecordVersion, ValidationIncident
from app.services.benchmarks import run_benchmark
from app.services.demo import recover_guided_demo, run_guided_demo
from app.services.ingestion import ingest_records
from app.services.metrics import get_dashboard_metrics


def _company_record():
    return {"name": "Test Synthetic Company", "domain": "test-company.demo.example",
            "industry": "Analytics", "headquarters": "Toronto, Canada"}


def test_ingestion_is_idempotent_and_tracks_changes(db_session):
    created = ingest_records(db_session, "companies", [_company_record()], idempotency_key="companies-test-1")
    repeated_key = ingest_records(db_session, "companies", [_company_record()], idempotency_key="companies-test-1")
    assert repeated_key.id == created.id
    assert created.inserted_count == 1
    assert db_session.query(Company).count() == 1

    duplicate = ingest_records(db_session, "companies", [_company_record()])
    assert duplicate.duplicate_count == 1
    changed = _company_record() | {"industry": "Updated Analytics"}
    updated = ingest_records(db_session, "companies", [changed])
    assert updated.updated_count == 1
    history = db_session.query(RecordVersion).filter_by(dataset_name="companies").order_by(RecordVersion.version).all()
    assert [row.version for row in history] == [1, 2]
    assert history[1].before_snapshot["industry"] == "Analytics"
    assert history[1].snapshot["industry"] == "Updated Analytics"


def test_validator_detects_drift_missing_stale_and_broken_references(db_session):
    company = ingest_records(db_session, "companies", [_company_record()])
    company_id = db_session.query(Company).one().id
    rows = [
        {"company_id": str(company_id), "title": "Missing title?", "location": "Remote"},
        {"company_id": str(uuid4()), "title": "Broken reference role", "location": "Remote", "posted_on": date.today().isoformat()},
        {"company_id": str(company_id), "title": "Old role", "location": "Remote", "posted_on": date.today().isoformat(),
         "source_updated_at": (datetime.now(timezone.utc) - timedelta(days=400)).isoformat()},
        {"company_id": str(company_id), "title": "Drift role", "location": "Remote", "posted_on": date.today().isoformat(), "new_field": "unknown"},
    ]
    batch = ingest_records(db_session, "job_postings", rows)
    categories = {incident.category for incident in db_session.query(ValidationIncident).all()}
    assert batch.status == "partial"
    assert batch.rejected_count == 3
    assert batch.inserted_count == 1
    assert categories == {"missing_fields", "broken_reference", "stale_record", "schema_drift"}


def test_manual_replay_recovers_repaired_failed_batch(db_session):
    company = ingest_records(db_session, "companies", [_company_record()])
    company_id = db_session.query(Company).one().id
    bad = {"id": str(uuid4()), "company_id": str(company_id), "location": "Remote", "posted_on": date.today().isoformat()}
    failed = ingest_records(db_session, "job_postings", [bad])
    assert failed.status == "failed"
    repaired = bad | {"title": "Replayed role"}
    replay = ingest_records(db_session, "job_postings", [repaired], source="manual-replay", replay_of=failed.id, attempt=2)
    assert replay.status == "completed"
    assert replay.inserted_count == 1
    assert replay.replay_of == failed.id


def test_guided_demo_recovers_incidents_and_benchmark_measures(db_session):
    demo = run_guided_demo(db_session)
    assert len(demo["batches"]) == 7
    assert demo["defect_batch"].rejected_count == 3
    metrics_before = get_dashboard_metrics(db_session)
    assert metrics_before["open_incidents"] >= 3
    recovered = recover_guided_demo(db_session)
    assert recovered.status == "completed"
    assert get_dashboard_metrics(db_session)["open_incidents"] == 0

    benchmark = run_benchmark(db_session, 2)
    assert benchmark.total_records == 12
    assert benchmark.elapsed_ms > 0
    assert benchmark.records_per_second > 0
    assert all(row["status"] == "completed" for row in benchmark.dataset_results.values())

