from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.schemas.datasets import DatasetSummary, HealthResponse
from app.services.summaries import get_dataset_summary

router = APIRouter(prefix="/api/v1")


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health(db: Session = Depends(get_db)) -> HealthResponse:
    db.execute(text("SELECT 1"))
    return HealthResponse(status="ok", service=get_settings().app_name)


@router.get("/datasets/summary", response_model=list[DatasetSummary], tags=["datasets"])
def dataset_summary(db: Session = Depends(get_db)) -> list[dict[str, str | int]]:
    return get_dataset_summary(db)
