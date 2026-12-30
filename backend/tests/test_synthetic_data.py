from app.models import Company
from app.services.synthetic_data import seed_synthetic_data, stable_company_id
from app.services.summaries import get_dataset_summary


def test_seed_is_repeatable_and_connects_datasets(db_session):
    first_added = seed_synthetic_data(db_session)
    second_added = seed_synthetic_data(db_session)

    assert first_added == 3
    assert second_added == 0
    assert db_session.query(Company).count() == 3
    assert stable_company_id("northstar-analytics") == stable_company_id("northstar-analytics")
    assert {row["name"]: row["count"] for row in get_dataset_summary(db_session)} == {
        "companies": 3,
        "employees": 6,
        "job_postings": 3,
        "website_technologies": 6,
        "mobile_apps": 3,
        "developer_repositories": 3,
    }
