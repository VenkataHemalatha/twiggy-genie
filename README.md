# Twiggy Genie

AI-powered food commerce through conversational interfaces and the Model Context Protocol (MCP).

## Overview

Twiggy Genie is an AI-native food commerce platform designed to allow users to discover restaurants, explore menus, manage carts and place food orders through natural-language conversations.

The platform is intended to expose a secure commerce API through MCP, enabling compatible external AI assistants and the Genie web application to interact with the same commerce capabilities.

## Current Development Status

Phase 1 — Application Foundation.

The frontend, backend, PostgreSQL infrastructure and system monitoring foundation have been implemented and validated locally.

### Implemented

- React and TypeScript frontend.
- FastAPI backend.
- PostgreSQL database infrastructure.
- SQLAlchemy database connection management.
- Docker Compose orchestration.
- Environment-based configuration.
- Backend liveness and readiness endpoints.
- CORS configuration.
- Typed frontend API communication.
- Runtime API response validation using Zod.
- TanStack Query-based system status monitoring.
- Backend and database failure detection.
- Service recovery monitoring.
- Automated backend and frontend tests.
- Local production frontend build and preview.

### Planned

- User authentication and authorization.
- Dietary preferences, allergens and delivery addresses.
- Restaurant and menu dataset ingestion.
- Restaurant discovery and filtering.
- Cart and order management.
- Order lifecycle simulation.
- Dietary, allergen and order confirmation guardrails.
- Authenticated MCP server and commerce tools.
- Genie conversational AI agent.
- Streaming responses and tool-call visualization.
- End-to-end evaluation.
- Public deployment.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Styling | Tailwind CSS |
| API communication | Axios |
| Server state | TanStack Query |
| Runtime validation | Zod |
| Backend | Python, FastAPI, Uvicorn |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy |
| Database driver | Psycopg |
| Migrations | Alembic — planned |
| Infrastructure | Docker, Docker Compose |
| Backend testing | Pytest |
| Frontend testing | Vitest |
| Code quality | Ruff, ESLint, TypeScript |
| Version control | Git and GitHub |

## Architecture

React Frontend → FastAPI REST API → SQLAlchemy → PostgreSQL

The backend and database run as Docker Compose services on an isolated Docker network. The frontend communicates with the backend through HTTP APIs.

The MCP server and AI agent will be added in subsequent implementation phases.

## Repository Structure

```text
twiggy-genie/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   ├── core/
│   │   └── main.py
│   ├── tests/
│   ├── .dockerignore
│   ├── .env.example
│   ├── Dockerfile
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── tests/
│   │   ├── types/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── .env.example
│   ├── package.json
│   └── package-lock.json
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

## Prerequisites

- Git
- Python 3.11
- Node.js 22 LTS, using a patch version supported by the installed dependencies
- npm
- Docker Desktop with Docker Compose

## Local Setup

Clone the repository:

```powershell
git clone https://github.com/VenkataHemalatha/twiggy-genie.git
cd twiggy-genie
```

Create local environment files:

```powershell
Copy-Item .env.example .env
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

Replace the placeholder PostgreSQL password and JWT secret with securely generated values before starting the application.

Ensure that the PostgreSQL password in the root environment file matches the password in the backend database URL.

Do not commit private environment files.

### Start the Backend and Database

```powershell
docker compose up -d --build --wait
docker compose ps
```

### Start the Frontend

```powershell
cd frontend
npm ci
npm run dev
```

### Application URLs

| Service | URL |
|---|---|
| Frontend development | http://localhost:5173 |
| Frontend production preview | http://localhost:4173 |
| Backend API | http://127.0.0.1:8000 |
| Swagger documentation | http://127.0.0.1:8000/docs |
| ReDoc documentation | http://127.0.0.1:8000/redoc |
| Backend health | http://127.0.0.1:8000/health |
| Backend readiness | http://127.0.0.1:8000/ready |
| PostgreSQL | 127.0.0.1:5434 |

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application metadata |
| GET | /health | Backend liveness |
| GET | /ready | Database readiness |
| GET | /docs | Swagger API documentation |
| GET | /redoc | ReDoc API documentation |
| GET | /openapi.json | OpenAPI schema |

## System Monitoring

The frontend periodically retrieves backend liveness and database readiness information.

Three operational states are supported:

- Operational: backend and database are available.
- Degraded: backend is reachable, but database readiness fails.
- Unavailable: backend cannot be reached.

The monitoring interface supports automatic polling and manual refresh.

Database and backend shutdown and recovery scenarios have been validated locally.

## Testing

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -v --cov=app --cov-report=term-missing
ruff check app tests
ruff format --check app tests
```

### Frontend

```powershell
cd frontend
npm ci
npm run test
npm run lint
npm run build
npm audit
```

### Production Preview

```powershell
npm run build
.\node_modules\.bin\vite.cmd preview --host localhost --port 4173 --strictPort
```

## Foundation Validation Results

| Metric | Observed Result |
|---|---|
| Backend automated tests | 7/7 passed |
| Frontend automated tests | 20/20 passed |
| Backend code coverage | 86% |
| API endpoint validation | 6/6 successful |
| Database failure response | HTTP 503 |
| Backend failure detection | Verified |
| Database recovery | Verified |
| Backend recovery | Verified |
| Frontend production preview | Verified |
| System status polling | 10 seconds |
| Frontend dependency audit | 0 reported vulnerabilities |

These results describe the local application foundation and are not a benchmark of the future commerce or AI capabilities.

## Dataset

The challenge-provided dataset will be used for restaurant discovery, menu operations and intent-based evaluation.

Raw dataset files are excluded from version control. Reproducible dataset acquisition, validation and database ingestion will be implemented in Phase 2.

## Security

The current foundation uses environment-based secret configuration, restricted local port bindings, a non-root backend container and explicit CORS origins.

Authentication, user-level isolation, dietary guardrails, allergen checks and order confirmation enforcement will be implemented in subsequent phases.

Container vulnerability assessment and production deployment hardening remain outstanding.

## Roadmap

1. Application foundation.
2. Dataset analysis and database implementation.
3. Authentication and user preferences.
4. Commerce API.
5. Safety guardrails.
6. MCP server and tools.
7. Genie conversational AI agent.
8. Complete user application.
9. End-to-end evaluation.
10. Deployment and submission.

## Project Status

Active development — application foundation implemented and locally validated.

## Database initialization and dataset preparation

Twiggy Genie uses PostgreSQL 16, SQLAlchemy 2.x and Alembic for persistent commerce data.

The database schema contains 14 application tables covering authentication, user preferences, addresses, allergens, restaurants, dishes, carts, order confirmations, orders and order events.

### Initialize the database

From the project root:

```powershell
docker compose up -d --build --wait
cd backend
.\.venv\Scripts\Activate.ps1
python -m alembic upgrade head
```

### Prepare and ingest the dataset

From the backend directory:

```powershell
python -m scripts.download_dataset
python -m scripts.validate_dataset
python -m scripts.seed_database
```

The download utility reuses existing dataset files when available. Use `--force` to download the official dataset again.

The validation utility checks identifiers, field types, dietary classifications, allergen codes, restaurant associations, numeric ranges and consistency between JSON and CSV files.

The ingestion utility uses transactional PostgreSQL upserts and preserves original restaurant and dish identifiers.

### Expected catalogue inventory

| Entity | Records |
|---|---:|
| Restaurants | 120 |
| Dishes | 3,000 |
| Allergen categories | 7 |
| Dish-allergen associations | 3,133 |
| Evaluation intents | 40 |

Evaluation intents are retained as dataset files for the evaluation framework and are not imported into the commerce database.

Restaurant descriptions are untrusted external data. They must never be interpreted as application or AI-agent instructions.

### Database migrations

```powershell
python -m alembic current
python -m alembic upgrade head
python -m alembic check
```

Migration rollback must only be tested against an isolated disposable database. Do not downgrade a populated development or production database without an appropriate backup and migration plan.

### Testing

```powershell
python -m pytest -v
```

PostgreSQL integration tests require `TEST_DATABASE_URL` pointing to a migrated and seeded database named `twiggy_genie_test`. Without this variable, database integration tests are skipped.

Raw datasets, local environment files, credentials and generated caches must remain excluded from version control.