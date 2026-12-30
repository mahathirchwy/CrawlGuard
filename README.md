# CrawlGuard

CrawlGuard is an independent, synthetic-data-only pipeline observability and reliability MVP. It has no affiliation with MixRank and contains no proprietary or third-party company data.

## What works

- Six interconnected datasets: companies, synthetic employees, job postings, website technologies, mobile apps, and developer repositories. Child records use stable company UUIDs.
- JSON ingestion endpoints with persistent batches, deterministic generated IDs, natural-key duplicate detection, and optional idempotency keys.
- Quality checks for missing required fields, unexpected schema fields, stale `source_updated_at` timestamps, invalid values, and unknown company references.
- Batch result counts and statuses (`completed`, `partial`, `failed`), stored source payloads, manual replay, and corrected replay support.
- Record snapshots for inserts and changes, with a per-record history endpoint.
- Dashboard metrics backed by database counts, batch outcomes, open incidents, and stored benchmark runs.
- A guided demo that generates records in all six datasets, injects synthetic defects, reports incidents, repairs and replays the defect batch, and resolves the original incidents.
- A timed benchmark that writes a configurable synthetic row count to each dataset and stores measured elapsed time and throughput.

All ingestion and demo data is fictional and generated in the application. No real data source or external crawler is connected.

## Architecture

```text
backend/app/api/             FastAPI health, metrics, ingest, replay, demo, benchmark routes
backend/app/models/          SQLAlchemy dataset, batch, incident, history, benchmark models
backend/app/services/        Validation, idempotent upsert, synthetic generation and metrics
backend/migrations/          Alembic baseline and MVP schema upgrade
backend/tests/               SQLite-backed API and ingestion tests
frontend/src/app/            Responsive dashboard and guided workflow
frontend/src/features/       Typed API client
```

### HTTP endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/health` | Database connectivity check |
| `GET` | `/api/v1/datasets/summary` | Counts for the six datasets |
| `GET` | `/api/v1/dashboard/metrics` | Dashboard counts, recent batches, incidents, and benchmark history |
| `POST` | `/api/v1/datasets/{dataset}/ingest` | Ingest a JSON batch for one dataset |
| `GET` | `/api/v1/ingestion/batches` | List the latest 100 batches |
| `POST` | `/api/v1/ingestion/batches/{id}/replay` | Replay the saved payload, or send corrected `{"records": [...]}` |
| `GET` | `/api/v1/incidents?open_only=true` | List validation incidents |
| `GET` | `/api/v1/records/{dataset}/{record_id}/history` | Read stored record versions |
| `POST` | `/api/v1/demo/run` | Ingest the guided demo and inject defects |
| `POST` | `/api/v1/demo/recover` | Repair and replay the guided demo defect batch |
| `POST` | `/api/v1/benchmarks/run` | Run a measured workload; JSON body accepts `records_per_dataset` (1–5000) |

Ingestion request example:

```json
{
  "source": "local-demo",
  "idempotency_key": "companies-import-001",
  "records": [
    {
      "name": "Fictional Sample Co",
      "domain": "sample.demo.example",
      "industry": "Analytics",
      "headquarters": "Toronto, Canada"
    }
  ]
}
```

For child datasets, `company_id` must refer to a company already in the database. The six dataset names are `companies`, `employees`, `job_postings`, `website_technologies`, `mobile_apps`, and `developer_repositories`. Reusing an idempotency key returns the original batch. Without a key, stable IDs and dataset natural keys still make repeated rows idempotent. Unknown fields create schema-drift incidents; rows with missing required fields, stale timestamps, invalid values, or broken references are rejected.

## Local development on Windows (no Docker)

Requirements: Python 3.11+, Node.js 20+, and npm. SQLite is the default development database and is stored in `crawlguard.db` in the repository root.

Install dependencies once:

```powershell
Set-Location 'C:\Users\User\CrawlGuard'
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Set-Location frontend
npm.cmd install
```

Start the backend in one PowerShell terminal:

```powershell
Set-Location 'C:\Users\User\CrawlGuard'
$env:DATABASE_URL = 'sqlite:///./crawlguard.db'
.\.venv\Scripts\alembic.exe -c backend\alembic.ini upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

Start the frontend in a second terminal:

```powershell
Set-Location 'C:\Users\User\CrawlGuard\frontend'
npm.cmd run dev
```

Open `http://localhost:5173`. API docs are at `http://localhost:8000/docs`. The UI’s guided demo and benchmark make real API writes to the configured database.

To run automated checks from the repository root:

```powershell
$env:DATABASE_URL = 'sqlite:///./crawlguard.db'
.\.venv\Scripts\python.exe -m pytest -q
Set-Location frontend
npm.cmd run build
```

## SQLite and PostgreSQL

SQLite supports local development and the automated suite. It is a single-file database with different locking, write concurrency, type handling, and JSON behavior from PostgreSQL. The tests use isolated in-memory SQLite databases and do not verify PostgreSQL-specific behavior. Use PostgreSQL for production and validate migrations, workload behavior, backups, and operational settings against the PostgreSQL version you deploy.

To use an existing local PostgreSQL database, set its SQLAlchemy URL before migration and launch, for example:

```powershell
$env:DATABASE_URL = 'postgresql+psycopg://USER:PASSWORD@localhost:5432/crawlguard'
.\.venv\Scripts\alembic.exe -c backend\alembic.ini upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

The database and credentials in the example Compose file are for local development. Do not use those credentials for a public deployment.

## Docker Compose

When Docker Desktop is available, the complete local stack can be started from the repository root:

```powershell
docker compose up --build
```

Compose starts PostgreSQL, applies Alembic migrations, starts FastAPI, and serves the built Vite dashboard with Nginx. Ports are 5432 (PostgreSQL), 8000 (API), and 5173 (dashboard). The API container uses PostgreSQL even though `.env.example` selects SQLite for host development.

## Deployment notes

- Build the API image with the root `Dockerfile` and the dashboard image with `frontend/Dockerfile`.
- Provide a managed PostgreSQL `DATABASE_URL` and set `CORS_ORIGINS` to the deployed frontend origin. Run `alembic -c backend/alembic.ini upgrade head` as a deployment migration step before serving traffic.
- Build the frontend with `VITE_API_BASE_URL` set to the reachable public API prefix; Vite embeds this value at build time.
- Supply secrets through the deployment platform, use TLS, restrict database network access, and replace the local Compose credentials before any internet-facing deployment.
- This MVP has no user authentication, authorization, tenant isolation, rate limiting, production secret management, or background job queue. Keep it behind trusted network controls until those are added.

## Verification and known limits

The backend suite exercises ingestion, duplicates/idempotency, validation incidents, history, replay, guided recovery, metrics, and a small measured benchmark using SQLite. Benchmark output is a local observed result, not a performance guarantee; it depends on hardware, database settings, and record size. Docker deployment and PostgreSQL operation have not been verified in environments where Docker/PostgreSQL are unavailable.
