def test_health_checks_database(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_summary_has_all_six_datasets(client):
    response = client.get("/api/v1/datasets/summary")
    assert response.status_code == 200
    assert [row["name"] for row in response.json()] == [
        "companies", "employees", "job_postings", "website_technologies", "mobile_apps", "developer_repositories"
    ]
    assert all(row["count"] == 0 for row in response.json())
