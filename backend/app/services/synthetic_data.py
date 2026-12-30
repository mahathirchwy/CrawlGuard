"""Deterministic, fictional seed records for local development and demos."""
from datetime import date
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Company, DeveloperRepository, Employee, JobPosting, MobileApp, WebsiteTechnology

SYNTHETIC_COMPANIES = (
    {"slug": "northstar-analytics", "name": "Northstar Analytics", "domain": "northstar.example", "industry": "Analytics", "headquarters": "Toronto, Canada"},
    {"slug": "cedar-cloud", "name": "Cedar Cloud Systems", "domain": "cedarcloud.example", "industry": "Cloud software", "headquarters": "Vancouver, Canada"},
    {"slug": "copperline-health", "name": "Copperline Health", "domain": "copperline.example", "industry": "Health technology", "headquarters": "Montreal, Canada"},
)


def stable_company_id(slug: str):
    """Return a stable UUID for a synthetic company slug across environments."""
    return uuid5(NAMESPACE_URL, f"crawlguard:synthetic-company:{slug}")


def _record_id(dataset: str, stable_key: str):
    return uuid5(NAMESPACE_URL, f"crawlguard:synthetic:{dataset}:{stable_key}")


def seed_synthetic_data(db: Session) -> int:
    """Insert the fixed demo graph once; return the number of companies added."""
    added = 0
    for index, details in enumerate(SYNTHETIC_COMPANIES):
        company_id = stable_company_id(details["slug"])
        company = db.scalar(select(Company).where(Company.id == company_id))
        if company is None:
            company = Company(id=company_id, **{key: value for key, value in details.items() if key != "slug"})
            db.add(company)
            added += 1
        db.flush()
        if company.employees:
            continue

        slug = details["slug"]
        company.employees.extend([
            Employee(id=_record_id("employees", f"{slug}:avery"), name=f"Avery {index + 1} Morgan", title="Data Operations Lead", email=f"avery@{details['domain']}"),
            Employee(id=_record_id("employees", f"{slug}:riley"), name=f"Riley {index + 1} Chen", title="Platform Engineer", email=f"riley@{details['domain']}"),
        ])
        company.job_postings.append(JobPosting(id=_record_id("job-postings", slug), title="Senior Data Engineer", location=details["headquarters"], posted_on=date(2026, 1, 15)))
        company.website_technologies.extend([
            WebsiteTechnology(id=_record_id("website-technologies", f"{slug}:react"), technology="React", category="Frontend", detected_on=date(2026, 1, 10)),
            WebsiteTechnology(id=_record_id("website-technologies", f"{slug}:postgresql"), technology="PostgreSQL", category="Database", detected_on=date(2026, 1, 10)),
        ])
        company.mobile_apps.append(MobileApp(id=_record_id("mobile-apps", slug), name=f"{details['name']} Field Notes", platform="ios", store_id=f"synthetic.{slug}.ios"))
        company.developer_repositories.append(DeveloperRepository(id=_record_id("repositories", slug), name=f"{slug}-data-kit", language="Python", stars=20 + index * 7, url=f"https://code.example/{slug}/data-kit"))
    db.commit()
    return added
