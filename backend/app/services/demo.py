"""Repeatable fictional data and a guided defect/recovery scenario."""
from datetime import date, datetime, timedelta, timezone
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import IngestionBatch, ValidationIncident
from app.services.ingestion import DATASET_SPECS, ingest_records

DATASETS = tuple(DATASET_SPECS)


def _stable_id(token: str, dataset: str, key: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"crawlguard:{token}:{dataset}:{key}"))


def build_synthetic_records(dataset: str, count: int, token: str) -> list[dict]:
    """Create deterministic rows; callers ingest companies before child datasets."""
    today = date.today().isoformat()
    fresh = datetime.now(timezone.utc).isoformat()
    companies = [
        {"id": _stable_id(token, "companies", str(i)), "name": f"Sample Company {i + 1}",
         "domain": f"{token}-{i + 1}.demo.example", "industry": ("Analytics", "Cloud", "Health")[i % 3],
         "headquarters": ("Toronto, Canada", "Vancouver, Canada", "Montreal, Canada")[i % 3],
         "source_updated_at": fresh}
        for i in range(count)
    ]
    if dataset == "companies":
        return companies

    rows: list[dict] = []
    for i in range(count):
        company_id = companies[i % count]["id"]
        record_id = _stable_id(token, dataset, str(i))
        common = {"id": record_id, "company_id": company_id, "source_updated_at": fresh}
        if dataset == "employees":
            common.update(name=f"Synthetic Person {i + 1}", title=("Data Engineer", "Product Analyst")[i % 2], email=f"person-{i + 1}@{token}-{i % count + 1}.demo.example")
        elif dataset == "job_postings":
            common.update(title=f"Synthetic Role {i + 1}", location="Remote, Canada", posted_on=today, status="open")
        elif dataset == "website_technologies":
            common.update(technology=f"Synthetic Stack {i + 1}", category=("Frontend", "Infrastructure")[i % 2], detected_on=today)
        elif dataset == "mobile_apps":
            common.update(name=f"Sample Mobile App {i + 1}", platform=("ios", "android")[i % 2], store_id=f"demo.{token}.app.{i + 1}")
        elif dataset == "developer_repositories":
            common.update(name=f"sample-repository-{i + 1}", language=("Python", "TypeScript")[i % 2], stars=i * 3, url=f"https://code.example/{token}/repository-{i + 1}")
        rows.append(common)
    return rows


def run_guided_demo(db: Session) -> dict:
    token = "guided-demo-v1"
    batches = []
    for dataset in DATASETS:
        batches.append(ingest_records(db, dataset, build_synthetic_records(dataset, 3, token), source="guided-demo"))

    company_ids = [row["id"] for row in build_synthetic_records("companies", 3, token)]
    now = datetime.now(timezone.utc)
    defects = [
        {"id": _stable_id(token, "job_postings", "repair-missing-title"), "company_id": company_ids[0], "location": "Toronto, Canada", "posted_on": date.today().isoformat()},
        {"id": _stable_id(token, "job_postings", "repair-reference"), "company_id": _stable_id("unknown", "companies", "missing"), "title": "Reference Check Role", "location": "Remote", "posted_on": date.today().isoformat()},
        {"id": _stable_id(token, "job_postings", "repair-stale"), "company_id": company_ids[1], "title": "Stale Record Role", "location": "Remote", "posted_on": date.today().isoformat(), "source_updated_at": (now - timedelta(days=365)).isoformat()},
        {"id": _stable_id(token, "job_postings", "schema-drift"), "company_id": company_ids[2], "title": "Schema Drift Role", "location": "Montreal, Canada", "posted_on": date.today().isoformat(), "unexpected_source_field": "synthetic"},
    ]
    defect_batch = ingest_records(db, "job_postings", defects, source="guided-demo-defects")
    return {"batches": batches + [defect_batch], "defect_batch": defect_batch}


def recover_guided_demo(db: Session) -> IngestionBatch:
    original = db.scalar(select(IngestionBatch).where(
        IngestionBatch.source == "guided-demo-defects"
    ).order_by(IngestionBatch.started_at.desc()))
    if original is None:
        raise ValueError("Run the guided demo before replaying its failed batch.")
    records = [dict(row) for row in original.payload]
    company_ids = [row["id"] for row in build_synthetic_records("companies", 3, "guided-demo-v1")]
    for row in records:
        row.pop("unexpected_source_field", None)
        row.setdefault("title", "Recovered Synthetic Role")
        if row.get("company_id") not in company_ids:
            row["company_id"] = company_ids[0]
        if row.get("source_updated_at"):
            row["source_updated_at"] = datetime.now(timezone.utc).isoformat()
    recovered = ingest_records(db, original.dataset_name, records, source="guided-demo-recovery",
                               replay_of=original.id, attempt=original.attempt + 1)
    if recovered.rejected_count == 0:
        db.execute(update(ValidationIncident).where(
            ValidationIncident.batch_id == original.id,
            ValidationIncident.resolved_at.is_(None),
        ).values(resolved_at=datetime.now(timezone.utc)))
        db.commit()
    return recovered


def repair_batch(db: Session, batch_id, records: list[dict] | None = None) -> IngestionBatch:
    original = db.get(IngestionBatch, batch_id)
    if original is None:
        raise LookupError("Ingestion batch not found.")
    replayed = ingest_records(db, original.dataset_name, records if records is not None else original.payload,
                              source="manual-replay", replay_of=original.id, attempt=original.attempt + 1)
    if records is not None and replayed.rejected_count == 0:
        db.execute(update(ValidationIncident).where(
            ValidationIncident.batch_id == original.id,
            ValidationIncident.resolved_at.is_(None),
        ).values(resolved_at=datetime.now(timezone.utc)))
        db.commit()
    return replayed
