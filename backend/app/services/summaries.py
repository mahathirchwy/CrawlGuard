from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Company, DeveloperRepository, Employee, JobPosting, MobileApp, WebsiteTechnology

DATASETS = (
    ("companies", "Companies", Company),
    ("employees", "Synthetic employees", Employee),
    ("job_postings", "Job postings", JobPosting),
    ("website_technologies", "Website technologies", WebsiteTechnology),
    ("mobile_apps", "Mobile apps", MobileApp),
    ("developer_repositories", "Developer repositories", DeveloperRepository),
)


def get_dataset_summary(db: Session) -> list[dict[str, str | int]]:
    return [
        {"name": name, "label": label, "count": db.scalar(select(func.count()).select_from(model)) or 0}
        for name, label, model in DATASETS
    ]
