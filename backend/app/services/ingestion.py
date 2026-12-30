"""Validated, idempotent ingestion and record-version services."""
from datetime import date, datetime, timezone
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import Date, DateTime, Integer, String, Text, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import (
    Company,
    DeveloperRepository,
    Employee,
    IngestionBatch,
    JobPosting,
    MobileApp,
    RecordVersion,
    ValidationIncident,
    WebsiteTechnology,
)

DATASET_SPECS: dict[str, dict[str, Any]] = {
    "companies": {"model": Company, "required": ("name", "domain", "industry", "headquarters"), "natural": ("domain",)},
    "employees": {"model": Employee, "required": ("company_id", "name", "title", "email"), "natural": ("company_id", "email")},
    "job_postings": {"model": JobPosting, "required": ("company_id", "title", "location", "posted_on"), "natural": ("company_id", "title", "location", "posted_on")},
    "website_technologies": {"model": WebsiteTechnology, "required": ("company_id", "technology", "category", "detected_on"), "natural": ("company_id", "technology")},
    "mobile_apps": {"model": MobileApp, "required": ("company_id", "name", "platform", "store_id"), "natural": ("platform", "store_id")},
    "developer_repositories": {"model": DeveloperRepository, "required": ("company_id", "name", "language", "url"), "natural": ("company_id", "name")},
}


def _parse_value(name: str, value: Any) -> Any:
    if value is None:
        return None
    if name in {"id", "company_id"}:
        return value if isinstance(value, UUID) else UUID(str(value))
    if name in {"posted_on", "detected_on"}:
        return value if isinstance(value, date) else date.fromisoformat(str(value))
    if name == "source_updated_at":
        if isinstance(value, datetime):
            return value
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if name == "stars":
        return int(value)
    return value


def _json_value(value: Any) -> Any:
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        normalized = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return normalized.astimezone(timezone.utc).isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def _snapshot(model: Any) -> dict[str, Any]:
    return {column.name: _json_value(getattr(model, column.name)) for column in model.__table__.columns}


def _incident(batch: IngestionBatch, category: str, message: str, record_id: UUID | None = None) -> ValidationIncident:
    return ValidationIncident(
        batch_id=batch.id,
        dataset_name=batch.dataset_name,
        category=category,
        record_id=record_id,
        severity="warning" if category == "schema_drift" else "error",
        message=message,
    )


def _mark_batch_failed(db: Session, batch_id: UUID, error: Exception) -> IngestionBatch:
    db.rollback()
    batch = db.get(IngestionBatch, batch_id)
    if batch is None:
        raise error
    batch.status = "failed"
    batch.error_message = str(error)[:2000]
    batch.completed_at = datetime.now(timezone.utc)
    db.add(_incident(batch, "processing_failure", "Database write failed; the saved batch payload can be replayed."))
    db.commit()
    db.refresh(batch)
    return batch


def ingest_records(
    db: Session,
    dataset_name: str,
    records: list[dict[str, Any]],
    *,
    source: str = "api",
    idempotency_key: str | None = None,
    replay_of: UUID | None = None,
    attempt: int = 1,
) -> IngestionBatch:
    """Persist a batch and upsert valid records. Bad rows become incidents."""
    if dataset_name not in DATASET_SPECS:
        raise ValueError(f"Unknown dataset '{dataset_name}'.")
    if idempotency_key:
        previous = db.scalar(select(IngestionBatch).where(IngestionBatch.idempotency_key == idempotency_key))
        if previous is not None:
            return previous

    batch = IngestionBatch(
        dataset_name=dataset_name,
        source=source,
        status="processing",
        records_received=len(records),
        payload=records,
        idempotency_key=idempotency_key,
        replay_of=replay_of,
        attempt=attempt,
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    batch_id = batch.id

    spec = DATASET_SPECS[dataset_name]
    model = spec["model"]
    allowed = set(model.__table__.columns.keys()) - {"created_at"}
    now = datetime.now(timezone.utc)
    stale_days = get_settings().stale_after_days

    for index, raw in enumerate(records):
        if not isinstance(raw, dict):
            batch.rejected_count += 1
            db.add(_incident(batch, "missing_fields", f"Record {index + 1} must be a JSON object."))
            continue
        extras = sorted(set(raw) - allowed)
        possible_id = None
        try:
            if raw.get("id"):
                possible_id = _parse_value("id", raw["id"])
        except (ValueError, TypeError):
            pass
        if extras:
            db.add(_incident(batch, "schema_drift", f"Unexpected fields: {', '.join(extras)}", possible_id))

        missing = [name for name in spec["required"] if raw.get(name) is None or raw.get(name) == ""]
        if missing:
            batch.rejected_count += 1
            db.add(_incident(batch, "missing_fields", f"Required fields missing: {', '.join(missing)}", possible_id))
            continue

        try:
            values = {name: _parse_value(name, value) for name, value in raw.items() if name in allowed}
            for column in model.__table__.columns:
                if column.name not in values or values[column.name] is None:
                    continue
                if isinstance(column.type, (String, Text)) and not isinstance(values[column.name], str):
                    raise TypeError(f"{column.name} must be text")
                if isinstance(column.type, Integer) and not isinstance(values[column.name], int):
                    raise TypeError(f"{column.name} must be an integer")
                if isinstance(column.type, Date) and not isinstance(values[column.name], date):
                    raise TypeError(f"{column.name} must be an ISO date")
                if isinstance(column.type, DateTime) and not isinstance(values[column.name], datetime):
                    raise TypeError(f"{column.name} must be an ISO datetime")
            natural_values = {name: values[name] for name in spec["natural"]}
            record_id = values.get("id") or uuid5(NAMESPACE_URL, f"crawlguard:ingest:{dataset_name}:{'|'.join(str(v) for v in natural_values.values())}")
            values["id"] = record_id
            if dataset_name != "companies" and db.get(Company, values["company_id"]) is None:
                batch.rejected_count += 1
                db.add(_incident(batch, "broken_reference", f"Company reference {values['company_id']} does not exist.", record_id))
                continue
            source_updated = values.get("source_updated_at")
            if source_updated is not None:
                if source_updated.tzinfo is None:
                    source_updated = source_updated.replace(tzinfo=timezone.utc)
                    values["source_updated_at"] = source_updated
                age_days = (now - source_updated).total_seconds() / 86400
                if age_days > stale_days:
                    batch.rejected_count += 1
                    db.add(_incident(batch, "stale_record", f"Record is {int(age_days)} days old; limit is {stale_days} days.", record_id))
                    continue

            conditions = [getattr(model, name) == value for name, value in natural_values.items()]
            current = db.scalar(select(model).where(*conditions))
            if current is None:
                current = db.get(model, record_id)
            if current is not None:
                record_id = current.id
                values["id"] = record_id
                old_snapshot = _snapshot(current)
                for name, value in values.items():
                    setattr(current, name, value)
                new_snapshot = _snapshot(current)
                if new_snapshot == old_snapshot:
                    batch.duplicate_count += 1
                    continue
                change_type = "updated"
                batch.updated_count += 1
                prior_version = db.scalar(select(func.max(RecordVersion.version)).where(
                    RecordVersion.dataset_name == dataset_name, RecordVersion.record_id == record_id
                )) or 0
                db.add(RecordVersion(dataset_name=dataset_name, record_id=record_id, batch_id=batch.id,
                                     version=prior_version + 1, change_type=change_type,
                                     before_snapshot=old_snapshot, snapshot=new_snapshot))
            else:
                current = model(**values)
                db.add(current)
                try:
                    db.flush()
                except SQLAlchemyError as error:
                    return _mark_batch_failed(db, batch_id, error)
                batch.inserted_count += 1
                db.add(RecordVersion(dataset_name=dataset_name, record_id=record_id, batch_id=batch.id,
                                     version=1, change_type="created", before_snapshot=None,
                                     snapshot=_snapshot(current)))
        except (ValueError, TypeError, OverflowError) as error:
            batch.rejected_count += 1
            db.add(_incident(batch, "invalid_value", f"Record {index + 1} has an invalid value: {error}", possible_id))

    batch.status = "partial" if batch.rejected_count and (batch.inserted_count or batch.updated_count or batch.duplicate_count) else (
        "failed" if batch.rejected_count else "completed"
    )
    batch.completed_at = datetime.now(timezone.utc)
    try:
        db.commit()
    except SQLAlchemyError as error:
        return _mark_batch_failed(db, batch_id, error)
    db.refresh(batch)
    return batch
