# CrawlGuard — Phase A foundation

CrawlGuard is an independent prototype for data pipeline observability and reliability. It is inspired by the general problem space of data infrastructure products; it is not affiliated with MixRank and contains no MixRank data. All included sample records are fictional and generated locally.

## Architecture

```text
frontend/                         React + Vite + TypeScript dashboard shell
backend/app/api/                  FastAPI routes and HTTP contracts
backend/app/core/                 Environment-backed settings
backend/app/db/                   SQLAlchemy base, engine, session dependency
backend/app/models/               Six linked datasets and pipeline operations
backend/app/services/             Dataset summary and deterministic demo data
backend/migrations/               Alembic schema migration environment
backend/tests/                    API and synthetic-data tests
```

The six datasets are companies, synthetic employees, job postings, website technologies, mobile apps, and developer repositories. Each related row uses a foreign key to a stable company UUID. Synthetic company IDs are UUIDv5 values derived from fixed fictional slugs, so repeated generation produces the same identifiers. Operational tables track ingestion batches, validation incidents, and record snapshots/version numbers.

## Requirements

- Python 3.11+
- Node.js 20 or newer and npm
- Docker Compose (for the PostgreSQL-backed stack)

## Local development

1. Copy `.env.example` to `.env`. The example config targets PostgreSQL from the host; for a quick API-only run without Docker, set `DATABASE_URL=sqlite:///./crawlguard.db`.
2. Install and migrate the backend:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   cd backend
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

3. In a second terminal, start the dashboard:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

Open `http://localhost:5173`. The API docs are at `http://localhost:8000/docs`; the health and dataset summary endpoints are `/api/v1/health` and `/api/v1/datasets/summary`.

To add the deterministic fictional demo graph to the configured database, run from the repository root after installing the backend:

```powershell
python -c "from app.db.session import SessionLocal; from app.services.synthetic_data import seed_synthetic_data; db=SessionLocal(); print(f'Added {seed_synthetic_data(db)} companies'); db.close()"
```

## Docker Compose

`docker compose up --build` starts PostgreSQL, runs the Alembic migration, starts the API, and serves the built dashboard. PostgreSQL is exposed on port 5432, the API on 8000, and the dashboard on 5173. The default Compose credentials are for local development only.

## Tests and frontend build

```powershell
pytest
cd frontend
npm run build
```

The Phase A API intentionally provides only health and aggregate dataset summary endpoints. Ingestion execution, incident workflows, authentication, and record-level browsing are outside this foundation phase.
