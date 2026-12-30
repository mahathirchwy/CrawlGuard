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


def test_api_ingestion_and_dashboard_metrics(client):
    payload = {"source": "pytest", "idempotency_key": "api-companies-once", "records": [
        {"name": "API Synthetic Co", "domain": "api-synthetic.demo.example", "industry": "Analytics", "headquarters": "Ottawa, Canada"}
    ]}
    first = client.post("/api/v1/datasets/companies/ingest", json=payload)
    second = client.post("/api/v1/datasets/companies/ingest", json=payload)
    assert first.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert first.json()["inserted_count"] == 1
    metrics = client.get("/api/v1/dashboard/metrics")
    assert metrics.status_code == 200
    assert metrics.json()["total_records"] == 1
    assert metrics.json()["total_batches"] == 1


def test_guided_demo_recovery_and_measured_benchmark_routes(client):
    demo = client.post("/api/v1/demo/run")
    assert demo.status_code == 200
    assert len(demo.json()["batches"]) == 7
    assert demo.json()["batches"][-1]["rejected_count"] == 3

    recovery = client.post("/api/v1/demo/recover")
    assert recovery.status_code == 200
    assert recovery.json()["status"] == "completed"
    assert client.get("/api/v1/dashboard/metrics").json()["open_incidents"] == 0

    benchmark = client.post("/api/v1/benchmarks/run", json={"records_per_dataset": 2})
    assert benchmark.status_code == 200
    assert benchmark.json()["total_records"] == 12
    assert benchmark.json()["elapsed_ms"] > 0
