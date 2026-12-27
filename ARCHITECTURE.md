# Twiggy Genie — System Architecture

## 1. System Overview

Twiggy Genie is an AI-powered simulated food ordering platform that supports
both natural-language conversations and traditional food discovery and ordering.

The system exposes an authenticated remote Model Context Protocol (MCP)
server, allowing compatible external AI assistants to interact with the same
commerce engine used by the web application.

The architecture separates presentation, conversational orchestration,
protocol adaptation, business logic, safety enforcement and persistence.

## 2. High-Level Architecture

```mermaid
flowchart TD
    U[Web Application User]
    X[External MCP Client]

    subgraph Frontend["Frontend - Vercel"]
        UI[React + TypeScript + Vite]
        G[Genie Chat]
        EX[Explore Food]
        OR[Orders and Account]
        UI --> G
        UI --> EX
        UI --> OR
    end

    subgraph Backend["Backend - Render / Docker"]
        API[FastAPI REST API]
        AUTH[Authentication and Authorization]
        AG[Genie Conversational Agent]
        MCP[Remote MCP Server]
        COM[Commerce Engine]
        SAFE[Deterministic Safety Policy]
        SIM[Order Lifecycle Simulator]

        API --> AUTH
        AUTH --> AG
        AUTH --> COM
        AG --> MCP
        MCP --> AUTH
        MCP --> COM
        COM --> SAFE
        COM --> SIM
    end

    DB[(Neon PostgreSQL)]
    LLM[Groq - GPT OSS 120B]

    U --> UI
    G -->|HTTPS / SSE| API
    EX -->|HTTPS REST| API
    OR -->|HTTPS REST| API
    X -->|Streamable HTTP / Bearer Token| MCP
    AG <-->|LLM Inference| LLM
    AUTH --> DB
    COM --> DB
    SIM --> DB
```

## 3. Technology Stack

| Layer | Technology | Responsibility |
|---|---|---|
| Presentation | React, TypeScript, Vite | Responsive web interface |
| API | FastAPI, Python | REST endpoints and request validation |
| Protocol | MCP Python SDK | Remote AI assistant integration |
| Agent | Groq, GPT-OSS 120B | Natural-language interpretation |
| Validation | Pydantic | Typed requests and responses |
| Persistence | PostgreSQL, SQLAlchemy | Transactional application data |
| Migrations | Alembic | Database schema management |
| Authentication | JWT, Argon2id | Identity and password protection |
| Deployment | Docker, Render, Vercel, Neon | Public application hosting |
| Testing | Pytest, Vitest | Automated regression testing |

## 4. Application Components

### 4.1 Frontend

The frontend provides five main application sections:

- Genie: conversational food discovery and ordering.
- Explore Food: traditional restaurant and dish search.
- Orders: order history, tracking and cancellation.
- Account: dietary preferences, allergens and delivery addresses.
- System: backend health and database readiness.

Both ordering interfaces use the same backend commerce engine and shared cart.

### 4.2 Authentication and User Management

The authentication subsystem supports:

- User registration and login.
- Argon2id password hashing.
- JWT bearer authentication.
- Token expiration and account-level token revocation.
- User-specific dietary preferences and allergen restrictions.
- Delivery address management.
- Independent evaluation identities.

Protected operations derive the user identity from validated authentication
credentials rather than trusting a user identifier supplied by the client.

### 4.3 Commerce Engine

The commerce engine is responsible for:

- Restaurant discovery and filtering.
- Menu retrieval and dish search.
- Dietary and allergen compatibility checks.
- Cart creation and modification.
- Quantity and budget validation.
- Delivery ETA estimation.
- Order preview and confirmation.
- Transactional order placement.
- Order tracking and cancellation.

A user has at most one active cart, and a cart contains dishes from a single
restaurant. The preferred budget is advisory, while an explicitly configured
cart budget is enforced as a hard limit.

### 4.4 Remote MCP Server

The MCP server exposes typed commerce tools using Streamable HTTP.

Each request requires a valid bearer token. MCP operations reuse the existing
commerce services and safety policies instead of implementing a separate
ordering system.

| Tool | Responsibility |
|---|---|
| search_restaurants | Discover matching restaurants |
| get_menu | Retrieve restaurant dishes |
| search_dishes | Search dishes across eligible restaurants |
| add_to_cart | Add a dish to the active cart |
| view_cart | Retrieve current cart |
| update_cart_item | Change item quantity |
| remove_cart_item | Remove a cart item |
| clear_cart | Empty the active cart |
| set_cart_budget | Configure the hard budget |
| preview_order | Validate cart and generate confirmation |
| confirm_high_value_order | Record additional high-value approval |
| place_order | Place an explicitly approved order |
| track_order | Retrieve order status and events |
| cancel_order | Cancel an eligible order |

The MCP interface was tested locally using the Python MCP SDK and MCP
Inspector. Public endpoint verification is a separate deployment check.

### 4.5 Genie Conversational Agent

The agent combines deterministic intent handling with LLM-assisted
interpretation.

The orchestration layer handles:

- Natural-language food discovery.
- Multi-turn conversation context.
- Dietary, allergen and budget constraints.
- MCP tool selection and execution.
- Cart modification.
- Explicit order approval.
- Structured tool traces and streamed application events.

The language model does not directly control the database or execute
order-placement tools without the application approval flow.

Conversation state is currently stored in process memory.

## 5. Conversational Ordering Sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as Genie Frontend
    participant Agent as Agent Controller
    participant LLM as Groq LLM
    participant MCP as MCP Server
    participant Commerce as Commerce Engine
    participant DB as PostgreSQL

    User->>UI: Request food
    UI->>Agent: Authenticated conversation turn
    opt LLM interpretation required
        Agent->>LLM: Interpret request
        LLM-->>Agent: Structured intent or tool request
    end
    Agent->>MCP: Search restaurants or dishes
    MCP->>Commerce: Execute authenticated operation
    Commerce->>DB: Retrieve eligible catalogue data
    DB-->>Commerce: Matching results
    Commerce-->>MCP: Validated response
    MCP-->>Agent: Tool result
    Agent-->>UI: Stream results and tool events

    User->>UI: Select dish and quantity
    UI->>Agent: Add selected dish
    Agent->>MCP: add_to_cart
    MCP->>Commerce: Validate and update cart
    Commerce->>DB: Persist cart

    User->>UI: Review order
    UI->>Agent: Request checkout
    Agent->>MCP: preview_order
    MCP->>Commerce: Validate cart and preferences
    Commerce->>DB: Store confirmation snapshot
    Commerce-->>UI: Order preview via MCP and agent

    User->>UI: Explicit approval
    UI->>Agent: Approval action
    opt Order total exceeds INR 2000
        Agent-->>UI: Request second approval
        User->>UI: Confirm high-value order
        UI->>Agent: Second approval action
        Agent->>MCP: confirm_high_value_order
    end
    Agent->>MCP: place_order
    MCP->>Commerce: Revalidate and place order
    Commerce->>DB: Atomic order transaction
    Commerce-->>UI: Order result via MCP and agent
```

## 6. Database Architecture

The relational database contains 14 application tables.

```mermaid
erDiagram
    USERS ||--|| USER_PROFILES : has
    USERS ||--o{ ADDRESSES : owns
    USERS ||--o{ USER_ALLERGENS : declares
    ALLERGENS ||--o{ USER_ALLERGENS : identifies

    RESTAURANTS ||--o{ DISHES : offers
    DISHES ||--o{ DISH_ALLERGENS : contains
    ALLERGENS ||--o{ DISH_ALLERGENS : identifies

    USERS ||--o{ CARTS : owns
    RESTAURANTS ||--o{ CARTS : serves
    ADDRESSES o|--o{ CARTS : delivers_to
    CARTS ||--o{ CART_ITEMS : contains
    DISHES ||--o{ CART_ITEMS : references

    USERS ||--o{ ORDER_CONFIRMATIONS : approves
    CARTS ||--o{ ORDER_CONFIRMATIONS : previews
    ADDRESSES ||--o{ ORDER_CONFIRMATIONS : references

    USERS ||--o{ ORDERS : places
    RESTAURANTS ||--o{ ORDERS : fulfils
    CARTS ||--o| ORDERS : converts_to
    ORDER_CONFIRMATIONS ||--o| ORDERS : authorizes

    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--o{ ORDER_EVENTS : records
```

### 6.1 Data Model

| Table | Responsibility |
|---|---|
| users | User identities and authentication |
| user_profiles | Diet, city, preferred budget and profile version |
| addresses | User-owned delivery addresses |
| allergens | Canonical allergen catalogue |
| user_allergens | User-specific allergen restrictions |
| restaurants | Restaurant catalogue and availability |
| dishes | Dish catalogue, prices and dietary metadata |
| dish_allergens | Dish-to-allergen associations |
| carts | Active and historical shopping carts |
| cart_items | Selected dishes and quantities |
| order_confirmations | Expiring order approval snapshots |
| orders | Persistent order records |
| order_items | Purchased dish and price snapshots |
| order_events | Order lifecycle history |

### 6.2 Dataset

| Data | Count |
|---|---:|
| Restaurants | 120 |
| Dishes | 3,000 |
| Cities | 6 |
| Canonical allergens | 7 |
| Dish-allergen associations | 3,133 |
| Supplied evaluation intents | 40 |

The supported cities are Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune.

The production Neon database was initialized using Alembic migrations and
validated dataset ingestion. Catalogue counts and migration consistency
were verified after initialization.

## 7. Deterministic Safety Architecture

Safety-critical decisions are enforced by backend code rather than relying
solely on LLM instructions.

### 7.1 Dietary Restrictions

- Vegetarian users receive vegetarian-compatible dishes.
- Jain users require vegetarian and Jain-friendly dishes.
- Eggetarian users may receive vegetarian and egg-based dishes.
- Non-vegetarian users may receive all supported dietary categories,
  subject to their allergen restrictions.

### 7.2 Allergen Restrictions

Declared dish allergens are compared against user restrictions.
Incompatible dishes are rejected during safety-sensitive commerce operations.

Unknown or invalid safety metadata is handled conservatively.

Catalogue metadata does not establish the absence of cross-contamination.
The application does not provide a medical guarantee of allergen safety.

### 7.3 Budget Enforcement

The backend distinguishes between a preferred budget and an explicit
hard cart budget. Cart mutations that exceed the hard limit are rejected.

Orders above INR 2,000 require an additional approval step.

### 7.4 Order Confirmation

Order preview generates a confirmation identifier with a five-minute
validity period.

Confirmation validation considers cart, profile and address versions,
the stored preview snapshot, expiration and approval state.

Order creation, confirmation consumption, cart conversion and the initial
order event are performed within a database transaction.

Repeated placement using an already consumed confirmation is handled
idempotently for the owning user.

The Genie web application separates explicit approval actions from ordinary
LLM tool selection. External MCP clients provide an approval attestation;
this does not independently prove that a human approved the operation.

### 7.5 Prompt Injection Resistance

Untrusted restaurant descriptions are excluded from agent-facing
restaurant projections. Tool results are treated as data rather than
authoritative instructions.

The backend retains control of authorization, dietary restrictions,
budget enforcement and order confirmation.

These measures reduce prompt-injection risk but do not establish
comprehensive resistance to every possible attack.

## 8. Order Lifecycle

```mermaid
stateDiagram-v2
    [*] --> PLACED
    PLACED --> ACCEPTED
    ACCEPTED --> PREPARING
    PREPARING --> OUT_FOR_DELIVERY
    OUT_FOR_DELIVERY --> DELIVERED
    PLACED --> CANCELLED
    ACCEPTED --> CANCELLED
    DELIVERED --> [*]
    CANCELLED --> [*]
```

The order simulator advances eligible orders using persisted transition
timestamps. Order events record lifecycle changes.

The simulator uses accelerated delivery transitions for demonstration.
The displayed ETA is estimated separately using preparation time and
delivery distance.

No real payment, restaurant fulfilment or physical delivery takes place.

## 9. API and Deployment Architecture

### 9.1 Public Endpoints

| Resource | URL |
|---|---|
| Web application | https://twiggy-genie-nine-amber.vercel.app |
| Backend | https://twiggy-genie-api-02a2.onrender.com |
| API documentation | https://twiggy-genie-api-02a2.onrender.com/docs |
| Health | https://twiggy-genie-api-02a2.onrender.com/health |
| Readiness | https://twiggy-genie-api-02a2.onrender.com/ready |
| MCP | https://twiggy-genie-api-02a2.onrender.com/mcp |
| Evaluation token | https://twiggy-genie-api-02a2.onrender.com/api/eval/token |

The evaluation token endpoint accepts diet, allergens, city and budget
and provisions an independent evaluation identity.

### 9.2 Deployment

```mermaid
flowchart LR
    GH[GitHub Repository]
    V[Vercel Frontend]
    R[Render Docker Backend]
    N[(Neon PostgreSQL)]
    G[Groq Cloud]
    C[External MCP Clients]

    GH -->|Frontend deployment| V
    GH -->|Backend deployment| R
    V -->|HTTPS| R
    C -->|Authenticated MCP| R
    R -->|TLS database connection| N
    R -->|HTTPS inference| G
```

Production credentials are configured through hosting environment variables.
Environment templates are committed without real credentials.

The frontend and backend have been deployed successfully, and the web
application has been manually accessed in an incognito browser.

## 10. Engineering Decisions and Trade-offs

| Decision | Benefit | Trade-off |
|---|---|---|
| Modular FastAPI backend | Shared services and simple deployment | Less independent scaling than microservices |
| PostgreSQL relational model | Transactions and integrity constraints | Requires schema and migration management |
| Shared REST and MCP services | Consistent business rules | Both interfaces depend on the same backend |
| Deterministic safety checks | Predictable safety enforcement | Cannot interpret every ambiguous request |
| Hybrid agent orchestration | Lower LLM usage and safer actions | Reduced flexibility for unsupported language patterns |
| Stateless MCP transport | Simpler deployment | Conversation continuity handled separately |
| In-memory conversation state | Low implementation overhead | Context can be lost after backend restart |
| Single-restaurant cart | Simpler checkout and fulfilment | No multi-restaurant checkout |
| Expiring confirmation snapshots | Prevents stale order approval | Users may need to preview again |
| Simulated delivery | Reproducible ordering demonstration | No real restaurant or courier integration |
| Free-tier cloud deployment | Low hosting cost | Cold starts and resource constraints |
| Hosted LLM inference | No local model infrastructure | Provider availability and rate limits |

## 11. Testing and Evaluation

The latest completed local regression suite recorded:

- Backend: 287 passing automated tests.
- Frontend: 41 passing automated tests.
- Combined: 328 passing automated tests.
- Backend code coverage: approximately 87%.
- MCP tools exposed: 14.

The evaluation framework measures task outcomes, observed safety violations,
tool-call counts, response latency and available token usage.

Evaluation includes the supplied 40 intents, multi-turn ordering journeys
and additional safety probes.

Not all evaluated tasks succeeded. Some require manual assessment, while
others were affected by catalogue limitations, intent interpretation or
provider rate limits. Evaluation results should be interpreted according
to the specific workload and observed evidence.

Token usage was measured where available; monetary cost was not established.

## 12. Known Limitations and Future Work

- Improve multi-turn task completion and semantic food discovery.
- Introduce durable conversation storage.
- Expand adversarial and prompt-injection evaluation.
- Strengthen production rate limiting and evaluation-account cleanup.
- Improve public MCP interoperability and verification.
- Introduce comprehensive production monitoring.
- Improve availability beyond free-tier hosting constraints.
- Integrate real restaurant, payment and delivery services only after
  appropriate security and operational validation.

The current implementation is a deployed hackathon prototype for
authenticated AI-assisted simulated food commerce.
