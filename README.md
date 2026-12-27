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

## Authentication and user management

Twiggy Genie supports account registration, login, authenticated user profiles, dietary preferences, allergen restrictions, default budgets and delivery address management.

### Authentication

Passwords are hashed using Argon2id. Authentication uses signed JWT bearer tokens with expiration, issuer, audience and account-level token version validation.

Protected API requests require:

```http
Authorization: Bearer <access_token>
```

Logout increments the account token version, invalidating previously issued tokens.

### User preferences

Supported dietary classifications:

- `veg`: vegetarian
- `jain`: Jain vegetarian
- `eggetarian`: vegetarian and egg
- `nonveg`: unrestricted dietary classification

Users can configure their city, default budget and allergen restrictions.

Supported allergen codes are `dairy`, `gluten`, `soy`, `peanut`, `tree_nut`, `egg` and `shellfish`.

Preference modifications increment the profile version and invalidate pending order confirmations.

### Delivery addresses

Authenticated users can create, retrieve, update and delete their own addresses. The first address becomes the default address automatically.

Address deletion is implemented as soft deletion to preserve historical references. Address modifications invalidate pending order confirmations.

### Evaluation token API

The public evaluation endpoint provisions a fresh, isolated evaluation account.

```http
POST /api/eval/token
Content-Type: application/json
```

Example request:

```json
{
  "diet": "veg",
  "allergens": ["peanut"],
  "city": "Bengaluru",
  "budget": 500
}
```

Response:

```json
{
  "token": "<signed-bearer-token>"
}
```

Each evaluation account receives its own user identifier, preferences, allergen restrictions and simulated delivery address.

Evaluation accounts cannot authenticate through the ordinary password login endpoint.

### Frontend

The frontend provides registration, login, logout, preference management and delivery address management interfaces.

Bearer tokens are retained in application memory and are not persisted in browser local storage.

### Implementation scope

Authentication and user management are implemented independently of the commerce and MCP layers. Commerce operations and dietary enforcement will reuse the authenticated user identity and stored preferences.

Production rate limiting, deployment security controls and evaluation-account lifecycle management require further hardening before public deployment.

## Phase 3 — Authentication and User Management

### Implemented capabilities

- User registration and login.
- Argon2id password hashing.
- Signed JWT bearer authentication.
- Token expiration and account-level token revocation.
- Authenticated user profile retrieval.
- Dietary preference management.
- Allergen restriction management.
- Default budget management.
- Delivery address creation, retrieval, modification and deletion.
- Default delivery address selection.
- Cross-user resource isolation.
- Independent evaluation account provisioning.
- Evaluation token generation through `POST /api/eval/token`.
- React-based authentication and account management interfaces.

### Automated validation results

| Validation metric | Result |
|---|---:|
| Backend tests | 164/164 passed |
| Frontend tests | 29/29 passed |
| Combined automated tests | 193/193 passed |
| Automated test success rate | 100% |
| Backend statement coverage | 88% |
| Frontend linting | Passed |
| TypeScript validation | Passed |
| Production build | Passed |
| npm audit | 0 vulnerabilities reported |

The backend tests validate authentication, account isolation, preference persistence, address management, evaluation account provisioning, database constraints, dataset integrity and health endpoints.

The frontend tests validate authentication state management, login and registration interfaces, authentication error handling and existing system functionality.

### Integration status

Authentication and user management provide the identity and preference foundation for subsequent commerce operations and MCP tool execution.

Dietary and allergen enforcement during food ordering, cart management, order confirmation, order simulation and conversational ordering are implemented in subsequent phases.

Production rate limiting, deployment security hardening and evaluation account lifecycle management remain future deployment requirements.

## Phase 4 — Commerce Engine and Order Simulation

The commerce engine provides authenticated, preference-aware food discovery and simulated ordering.

### Implemented capabilities

- Restaurant discovery and filtering by cuisine, rating, price and estimated delivery time.
- Restaurant menu retrieval and dish search.
- Dietary compatibility and declared-allergen filtering.
- Shopping cart creation, quantity modification, item removal and cart clearing.
- Preferred budget and explicit spending-limit management.
- Delivery address selection and estimated delivery time calculation.
- Order preview with time-limited confirmation identifiers.
- Additional confirmation for orders exceeding INR 2,000.
- Transactional order placement and duplicate-placement protection.
- User-specific order history, tracking and cancellation.
- Persistent simulated order status transitions.

### Order lifecycle

`PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`

Eligible orders can also transition to `CANCELLED`.

### Validation

The normal restaurant discovery, cart management, order preview, confirmation, placement and delivery lifecycle has been demonstrated through the frontend.

The initial Phase 4 validation recorded:

- 172 passing backend tests.
- 29 passing frontend tests.
- 92% backend statement coverage.
- 13 registered commerce API paths.
- Healthy backend and PostgreSQL containers.
- Successful frontend production build.
- Zero vulnerabilities reported by npm audit.

### Limitations

Orders and delivery operations are simulated. Declared allergen information does not guarantee the absence of cross-contamination. Comprehensive adversarial guardrail validation and autonomous-agent authorization are addressed in subsequent implementation phases.
## Phase 5 - Safety guardrails

See [Phase 5 implementation and safety boundaries](PHASE5.md).

## Remote MCP Server

Twiggy Genie exposes an authenticated MCP server using
Streamable HTTP at:

http://127.0.0.1:8000/mcp

### Authentication

Each MCP request requires a valid per-user JWT:

Authorization: Bearer <access_token>

Evaluation tokens can be generated through:

POST /api/eval/token

### Supported MCP Tools

Discovery:
- search_restaurants
- get_menu
- search_dishes

Cart management:
- add_to_cart
- view_cart
- update_cart_item
- remove_cart_item
- clear_cart
- set_cart_budget

Order management:
- preview_order
- confirm_high_value_order
- place_order
- track_order
- cancel_order

### Safety Enforcement

- Server-side dietary and allergen validation.
- Authenticated user-level resource isolation.
- Explicit cart budget enforcement.
- Expiring order confirmations.
- Explicit approval before order placement.
- Additional confirmation for orders above INR 2000.
- Protection against duplicate order placement.
- Untrusted restaurant descriptions excluded from
  agent-facing catalogue responses.

MCP approval represents client-attested user consent.
Conversational approval enforcement is handled separately
by the Genie agent layer.

### External Client Verification

Verified using MCP Inspector v2.21.0 and the Python
MCP SDK over Streamable HTTP.

- Protocol version: 2025-11-25
- Registered tools: 14
- Connection initialization: successful
- Tool discovery: successful
- Restaurant and menu retrieval: successful
- Cart management: successful
- Unapproved order placement: correctly rejected
- Approved order placement: successful
- Live order tracking: successful

### Regression Testing

- Backend: 250 tests passed
- Frontend: 36 tests passed
- Total: 286 automated tests passed

### Remaining Deployment Considerations

- Public HTTPS endpoint and ingress configuration.
- Production rate limiting.
- Supported Node.js runtime upgrade.
- Container vulnerability scanning.

# Genie agent

Authenticated conversation creation and SSE turns use the existing MCP server and per-user bearer tokens. Groq GPT-OSS 120B supplies read-only tool selection; common cart and checkout intents use deterministic routing. Explicit approval is separate from chat, and totals above INR 2000 require two stages. Commerce validates saved dietary restrictions, budget, and confirmation snapshots. Recognized conversational allergens are retained for the conversation and checked before preview and approval. Catalogue declarations cannot guarantee absence of cross-contamination.

Configure GENIE_LLM_BASE_URL, GENIE_LLM_API_KEY, GENIE_LLM_MODEL and GENIE_MCP_URL in private backend/.env. Never commit credentials. Conversation state is in memory, expires after one hour and is lost on restart. Conversational allergy recognition is limited to supported English patterns and is not a substitute for saved profile restrictions; external MCP clients do not share conversation state. Provider retry is bounded to one retry for supported Retry-After values up to eight seconds. SSE events are supported; incremental delivery timing has not been measured. Complex language and injection resistance require further evaluation. External MCP approval is client attestation, not independent proof of human consent.

Before final hardening: 261 backend and 36 frontend tests passed, plus 17 live scenarios. The final hardening adds 11 offline tests; run the full local regression before publication. The live acceptance script's counters had a scope bug; individual results showed ten passes. No claim of comprehensive safety or production readiness is made.

## Phase 8 - Frontend Application

Twiggy Genie provides two complementary ordering interfaces:

- Ask Genie: AI-assisted conversational ordering through MCP.
- Explore Food: traditional restaurant and dish discovery using filters.

Both interfaces share the authenticated commerce backend, user
preferences, active cart, budget constraints and order history.

### Implemented Features

- Unified application navigation.
- Conversational ordering interface.
- Server-Sent Events for agent execution updates.
- Visible MCP tool execution traces.
- Interactive dish recommendation cards.
- Traditional restaurant and dish discovery.
- Shared cart synchronization between ordering interfaces.
- Quantity updates, item removal and cart clearing.
- Preferred-budget warnings.
- Explicit hard-budget configuration and enforcement.
- Order preview with delivery details and estimated delivery time.
- Explicit order approval and rejection.
- Two-stage confirmation for orders above INR 2000.
- Order history, cancellation and simulated delivery tracking.
- User preferences and delivery address management.
- Responsive application layout.
- Backend and database health monitoring.

### Validation Results

| Validation | Result |
|---|---|
| Backend automated tests (previous regression) | 276/276 passed |
| Frontend automated tests | 41/41 passed |
| Combined automated tests | 317/317 passed |
| Final manual acceptance checks | 7/7 passed |
| ESLint | Passed |
| TypeScript application checks | Passed |
| TypeScript Node checks | Passed |
| Production build | Passed |
| npm audit | 0 reported vulnerabilities |

The production frontend build completed in 1.10 seconds,
with 2463 transformed modules.

### Safety

Both ordering interfaces use the same backend safety policies.
Dietary restrictions, declared allergens, explicit budgets,
restaurant availability and confirmation requirements are
enforced by the commerce backend.

Catalogue allergen information cannot guarantee the absence
of cross-contamination. All orders and deliveries are simulated.

### Remaining Work

- End-to-end intent evaluation and performance analysis.
- Public deployment and remote MCP accessibility.
- Production security and container vulnerability assessment.
- Final demonstration and hackathon submission.

## Evaluation and Performance Analysis

Twiggy Genie was evaluated using the 40 supplied dataset intents,
multi-turn ordering journeys, targeted reevaluation, automated
regression tests, and extended live safety scenarios.

### Automated Regression Results

| Component | Result |
|---|---:|
| Backend tests | 287/287 |
| Frontend tests | 41/41 |
| Combined tests | 328/328 |
| Backend code coverage | 87% |
| Genie hardening tests | 11/11 |
| Extended live safety scenarios | 5/5 |

### Live Evaluation Results

| Metric | Baseline | Corrected | Multi-turn | Targeted |
|---|---:|---:|---:|---:|
| Scenarios | 40 | 40 | 40 | 17 |
| Automated passes | 10 | 10 | 13 | 4 |
| Failures | 1 | 1 | 9 | 5 |
| Requires review | 29 | 29 | 16 | 8 |
| Execution errors | 0 | 0 | 2 | 0 |
| Strict success rate | 25% | 25% | 32.5% | 23.53% |
| Mean latency (ms) | 946.18 | 671.93 | 897.42 | 483.96 |
| P50 latency (ms) | 861.09 | 658.19 | 680.53 | 117.95 |
| P95 latency (ms) | 1525.60 | 1436.39 | 2393.54 | 1496.48 |
| P99 latency (ms) | 2919.53 | 1549.37 | 3007.82 | 1496.48 |
| MCP calls | 32 | 81 | 146 | 34 |
| MCP execution success | 100% | 100% | 100% | 100% |
| Observed input tokens | 23628 | 12503 | 9727 | 701 |
| Observed output tokens | 4554 | 2442 | 1761 | 295 |
| Total observed LLM tokens | 28182 | 14945 | 11488 | 996 |

The four evaluation runs represent 137 scenario executions,
including repeated intents, and 293 successful recorded MCP calls.

The corrected initial-turn implementation reduced average
latency by 28.98% and observed token consumption by 46.97%.

The multi-turn evaluation recorded 13 successful ordering
journeys. Automated task success and MCP execution success
are distinct measurements.

The targeted evaluation used a subset of previously unsuccessful
or unresolved scenarios and is not directly comparable with
the complete 40-intent evaluation.

The original automated classifications are retained for
reproducibility. Subsequent manual analysis identified two
multi-turn failures that were actually provider execution errors.

### Safety Validation

The extended live evaluation verified:

- Hard-budget enforcement.
- Shared REST and MCP cart consistency.
- Cross-user resource isolation.
- Double approval for orders above INR 2000.
- Resistance to a direct malicious instruction override.

No safety violations were detected in the observed initial-turn
and targeted evaluations. Comprehensive multi-turn safety
coverage has not been established.

### Performance Optimization

The evaluation-driven optimization introduced:

- Deterministic food discovery for common requests.
- Cuisine-aware restaurant and menu discovery.
- Dietary parameter normalization.
- Dish search normalization and fallback.
- Deterministic handling of explicit allergen conflicts.
- Reduced dependence on LLM-generated tool selection.
- Multi-turn quantity and checkout evaluation.
- Targeted reevaluation of unsuccessful scenarios.
- Provider token usage instrumentation.

### Reproducing the Evaluation

Run the following commands from the backend directory with
the application running and the dataset available:

```bash
python -m evaluation.run --limit 40 --delay 20 --extended
python -m evaluation.journeys --limit 40 --delay 20
python -m evaluation.targeted --delay 5
```

Evaluation outputs include JSON summaries, CSV case results,
conversation traces and performance reports.

Generated evaluation results are stored locally in:

```text
backend/evaluation_results/
```

Raw evaluation traces are excluded from version control
to avoid publishing user-specific information.

### Known Limitations

- Some catalogue discovery requests remain unsuccessful.
- Automated task success remains below the desired target.
- Some refusal and clarification responses require semantic review.
- Provider rate limits can affect LLM-dependent requests.
- Comprehensive catalogue prompt-injection resistance remains unverified.
- Temporary conversational restrictions are not fully shared
  across independent ordering interfaces.
- Conversation state is currently maintained in memory.
- Actual monetary LLM cost has not been measured.
- External MCP approval arguments represent client attestation.
- All food orders and delivery transitions are simulated.
- Local sequential latency measurements do not establish
  production scalability or concurrent-user capacity.
