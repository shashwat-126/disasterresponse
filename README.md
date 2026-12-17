# Emergency & Disaster Response Platform (EADRP)

An AI-assisted platform for disaster incident reporting, automated severity triage, multi-department coordination, resource management and response tracking.

Citizens report an incident; an ML service classifies its severity; the backend scores risk and priority, auto-assigns the right response departments, tracks SLAs, and only lets an incident be resolved once every assigned department has filed its action report.

## Measured Results

All numbers below were produced by the scripts in this repository (see [Testing & Benchmarks](#testing--benchmarks) to reproduce them).

| Area | Metric | Result |
| :--- | :--- | :--- |
| **ML triage** | Accuracy (held-out 20% split, 192 rows) | **91.7%** |
| | Weighted F1 | **0.917** (Logistic Regression baseline: 0.844, **+7.3 points**) |
| | CRITICAL-class recall | 100% (support = 8 test samples, so treat as indicative) |
| **Load test** | 50 concurrent users, 3 min, single local instance | **4,369 requests, 0 failures**, ~24 req/s overall |
| | `POST /incidents` (create + ML triage + auto-assign) | median 160 ms, **p95 330 ms**, p99 460 ms, ~8.8 req/s |
| | `GET /incidents` (list) | median 9 ms, p95 21 ms |
| **Tests** | Backend + ML pytest suite | 5 passing, 58% line coverage |

> Load-test numbers come from one machine running the whole stack in Docker. They show behaviour of this codebase under that setup, not production capacity.

## Features

- Citizen and admin incident reporting with GPS location capture and photo/video uploads
- ML severity classification with confidence, risk score, response priority, estimated response time, secondary hazards, recommendations and a human-readable explanation
- Rule-based fallback when the trained model is unavailable (responses flag `fallback_used`)
- Automatic assignment to one or more of 10 response departments, with escalation for higher severities
- Department dashboards, acknowledgement and progress updates, action reports with proof attachments
- Resource requests and allocation, damage assessment updates
- Duplicate-report detection (same disaster type within 2 km and 6 hours, Haversine distance)
- SLA tracking per severity and breach detection
- Notifications, audit logging, CSV export and downloadable incident PDF reports
- Admin analytics, JWT authentication and role-based access control
- Prometheus metrics exposed at `/metrics`

## Architecture

```text
┌─────────────────────┐
│    React + Vite     │
│      Frontend       │
└──────────┬──────────┘
           │ REST (JWT)
           ▼
┌─────────────────────┐        ┌───────────────────┐
│       FastAPI       │───────▶│    ML Service     │
│       Backend       │ /predict│  Random Forest   │
└───────┬─────┬───────┘        └───────────────────┘
        │     │
        ▼     ▼
┌────────────┐ ┌────────┐
│ PostgreSQL │ │ Redis  │
└────────────┘ └────────┘
```

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| Frontend | React, Vite, JavaScript (JSX) |
| Backend | FastAPI, SQLAlchemy, PostgreSQL (psycopg 3), JWT auth |
| ML | scikit-learn (Random Forest, Logistic Regression baseline), pandas, joblib |
| Infrastructure | Docker, Docker Compose, Kubernetes manifests, Terraform starter, Prometheus |
| Testing | pytest, pytest-cov, Locust |

## Core Workflow

```text
Incident reported
      │
      ▼
ML severity assessment ──▶ risk score & priority
      │
      ▼
Duplicate check ──▶ automatic department assignment
      │
      ▼
ASSIGNED ─▶ ACKNOWLEDGED ─▶ IN_PROGRESS ─▶ COMPLETED   (per department)
      │
      ▼
All departments completed ─▶ incident RESOLVED
```

An incident can only be marked **RESOLVED** after every assigned department has completed its action report.

### SLA targets

| Severity | Target resolution time |
| :--- | :--- |
| CRITICAL | 60 minutes |
| HIGH | 4 hours |
| MEDIUM | 12 hours |
| LOW | 24 hours |

An incident is flagged as breached if it is still open after its deadline, or was resolved after it.

## User Roles

- **Citizen:** register, report incidents with media and GPS, track status, receive notifications, download reports
- **Department staff:** view assigned incidents, acknowledge, update progress, submit action reports and proof, submit damage assessments, request resources
- **Administrator:** manage incidents and departments, approve resource requests, monitor progress and SLAs, view analytics and audit logs, export data

## Departments

Fire, Medical, Police, Emergency Response, Food & Relief, Electricity, Water Supply, Municipal Services, Disaster Management Authority, NGOs / Volunteers.

## AI Assessment

The ML service (`ml-service/`) exposes:

| Endpoint | Purpose |
| :--- | :--- |
| `GET /health` | Model readiness, version and training metrics |
| `POST /predict` | Severity for `{ disaster_type, people_affected, injuries }` |

- **Classes:** CRITICAL, HIGH, MEDIUM, LOW
- **Features:** people affected, injuries, log-scaled people affected, injury ratio, severity pressure, critical flag, disaster-type risk, one-hot disaster type (cyclone, drought, earthquake, flood, industrial fire, landslide, storm, wildfire)
- **Model:** Random Forest (240 trees, max depth 12), compared against a Logistic Regression baseline; both reported in `ml-service/artifacts/metadata.json`
- **Training data:** a CSV at `ml-service/data/training_data.csv` with columns `disaster_type`, `people_affected`, `injuries`, `severity`. The dataset is not committed to this repository.

## Quick Start (Docker)

### Prerequisites

Docker, Docker Compose and Git.

### Run the platform

```bash
git clone <repository-url>
cd disasterresponse

# Optional: override ports/credentials (defaults are in docker-compose.yml)
# create a .env in the project root, e.g. POSTGRES_PORT=5433

docker compose up --build
```

### Services

| Service | URL |
| :--- | :--- |
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API docs (Swagger) | http://localhost:8000/docs |
| Prometheus metrics | http://localhost:8000/metrics |
| ML service | http://localhost:8001 |
| ML health | http://localhost:8001/health |

Host ports are configurable through `POSTGRES_PORT`, `REDIS_PORT`, `ML_SERVICE_PORT`, `BACKEND_PORT` and `FRONTEND_PORT`. Tables and the default admin user are created automatically when the backend starts.

## Local Development (without Docker for the Python services)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt -r ml-service/requirements.txt
pip install pytest pytest-cov locust

# Start only the database (and Redis / ML service if you need them)
docker compose up -d postgres

# Scripts and tests run on the host, so point the app at the published Postgres port.
# Note the "+psycopg" driver prefix; plain "postgresql://" selects psycopg2, which is not installed.
export DATABASE_URL="postgresql+psycopg://eadrp:eadrp_password@localhost:5432/eadrp"
```

Use the port from your `POSTGRES_PORT` (for example `5433`) in the URL if you changed it.

## Seed Data

Departments and users are seeded by scripts (the backend must have started once so the tables exist):

```bash
python scripts/seed_departments.py
python scripts/seed_users.py
python scripts/seed_incidents.py   # optional sample incidents
```

Default accounts for **local development only**:

| Role | Email | Password |
| :--- | :--- | :--- |
| Admin | `admin@eadrp.com` | `Admin@1234` |
| Fire | `fire1@eadrp.com` | `FireStaff@123` |
| Medical | `medical1@eadrp.com` | `MedStaff@123` |
| Police | `police1@eadrp.com` | `PoliceStaff@123` |
| Emergency Response | `erf1@eadrp.com` | `ErfStaff@123` |
| Food & Relief | `relief1@eadrp.com` | `ReliefStaff@123` |
| Electricity | `electricity1@eadrp.com` | `ElecStaff@123` |
| Water Supply | `water1@eadrp.com` | `WaterStaff@123` |
| Municipal | `municipal1@eadrp.com` | `MuniStaff@123` |
| DMA | `dma1@eadrp.com` | `DmaStaff@123` |
| NGO | `ngo1@eadrp.com` | `NgoStaff@123` |

> **Security:** these credentials, the `SECRET_KEY` and the database password in `docker-compose.yml` are development defaults. Change all of them before any non-local deployment.

## Training the Model

Place the labeled dataset at `ml-service/data/training_data.csv`, then:

```bash
bash scripts/train_model.sh
cat ml-service/artifacts/metadata.json   # accuracy, weighted F1, per-class report, baseline comparison
```

Artifacts (`model.pkl`, `label_encoder.pkl`, `metadata.json`) are written to `ml-service/artifacts/`, which is mounted into the ML container.

## Testing & Benchmarks

### Unit and workflow tests with coverage

```bash
export DATABASE_URL="postgresql+psycopg://eadrp:eadrp_password@localhost:5432/eadrp"
pytest tests/backend tests/ml --cov=backend/app --cov=ml-service/app --cov-report=term-missing -v
```

Current suite: department auto-assignment, assignment idempotency, resolve-gating until all departments complete, API health, and ML prediction shape.

### Load test

With the stack running (`docker compose up`):

```bash
locust -f tests/load/locustfile.py --host http://localhost:8000 \
  --headless -u 50 -r 5 -t 3m --csv=results
cat results_stats.csv
```

The Locust user registers, logs in, creates incidents (ML triage and auto-assignment) and reads them back. Open `http://localhost:8089` instead of using `--headless` for the live UI.

## Project Structure

```text
disasterresponse/
├── backend/                 # FastAPI app
│   └── app/
│       ├── api/routes/      # auth, incidents, assignments, action_reports, allocations,
│       │                    # resource_requests, damage_updates, attachments, notifications,
│       │                    # analytics, dashboard, departments, audit, exports, health
│       ├── models/          # SQLAlchemy models
│       ├── schemas/         # Pydantic schemas
│       ├── services/        # assignment, SLA, duplicate detection, ML client, reports, ...
│       └── core/, db/, utils/
├── ml-service/              # FastAPI ML service
│   └── app/                 # train.py, predict.py, preprocess.py, explain.py, main.py
├── frontend/                # React + Vite
│   └── src/                 # pages, components, api, context, utils, styles
├── scripts/                 # seed_*.py, train_model.sh
├── tests/                   # backend/, ml/, load/, integration/
├── infra/
│   ├── k8s/                 # backend, ml, postgres, redis, hpa, ingress manifests
│   ├── terraform/           # infrastructure starter
│   └── monitoring/prometheus/
├── docker-compose.yml
└── README.md
```

## Deployment

The repository includes starting points, not a turnkey production setup:

- **Docker Compose** for local and demo deployment
- **Kubernetes manifests** in `infra/k8s/` (deployments, HPA, ingress, Postgres, Redis)
- **Terraform** starter in `infra/terraform/`
- **Prometheus** scrape config in `infra/monitoring/prometheus/` (backend `/metrics`)

Before production, configure secrets management, HTTPS, persistent database storage and backups, durable file storage for uploads, and log/monitoring pipelines.

## Troubleshooting

| Symptom | Cause and fix |
| :--- | :--- |
| `No module named 'psycopg2'` | `DATABASE_URL` uses `postgresql://`. Use `postgresql+psycopg://...`. |
| `Extra inputs are not permitted` on startup | A root `.env` contains variables the settings class does not declare. Settings classes are configured with `extra="ignore"`; make sure you have the latest code. |
| `failed to locate a name ('IncidentAssignment')` in seed scripts | All models must be imported before queries run. `backend/app/db/session.py` registers them; make sure you have the latest code. |
| `Training data not found` | Add `ml-service/data/training_data.csv` (see [Training the Model](#training-the-model)). Without a trained model the service uses its rule-based fallback. |
| Backend cannot reach Postgres from scripts | Scripts run on the host: use `localhost` and your published `POSTGRES_PORT`, not the `postgres` container hostname. |

## Limitations and Roadmap

- Test coverage is 58%. Services such as SLA, duplicate detection, notifications and reports have little direct test coverage.
- No CI pipeline is configured yet (a GitHub Actions workflow running pytest would be a natural next step).
- Model metrics rest on a single 80/20 split of 960 records and only 8 CRITICAL test samples; cross-validation and a larger dataset would give firmer numbers.
- The ML model sees only disaster type, people affected and injuries; richer signals (location, infrastructure, weather) are not used.
- Load results are from a single-instance local run.

## API Documentation

Interactive docs are served by the backend at `http://localhost:8000/docs` (Swagger UI) once the stack is running.
