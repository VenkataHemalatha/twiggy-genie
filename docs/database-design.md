# Twiggy Genie — Database Design

- **Design version:** 1.0
- **Implementation phase:** 2.6
- **Database:** PostgreSQL 16
- **ORM:** SQLAlchemy 2.x
- **Migration framework:** Alembic

## 1. Overview

Twiggy Genie uses a shared relational database to support authenticated food commerce, user preferences, restaurant discovery, dietary and allergen restrictions, cart management, order confirmation, order placement and simulated order tracking.

REST APIs, the Genie AI agent and external MCP clients must use the same authoritative commerce service layer.

## 2. Core Entities

| Table | Responsibility |
|---|---|
| users | Authentication and identity |
| user_profiles | Dietary preferences, city and budget |
| addresses | Delivery addresses and coordinates |
| allergens | Standard allergen catalogue |
| user_allergens | User allergen restrictions |
| restaurants | Restaurant catalogue |
| dishes | Menu items |
| dish_allergens | Dish allergen associations |
| carts | User shopping carts |
| cart_items | Selected dishes and quantities |
| order_confirmations | Preview and confirmation state |
| orders | Placed orders |
| order_items | Historical purchase snapshots |
| order_events | Order status history |

## 3. Design Rules

- Preserve original restaurant and dish identifiers.
- Use UUIDs for application-generated resource identifiers.
- Use NUMERIC and Decimal for monetary calculations.
- Store timezone-aware timestamps.
- Normalize user and dish allergen associations.
- Support vegetarian, Jain, eggetarian and non-vegetarian profiles.
- Support spice levels from zero to five.
- Allow duplicate dish names.
- Treat restaurant descriptions as untrusted data.
- Use structured restaurant availability fields.
- Maintain one active cart per user.
- Restrict each cart to one restaurant.
- Enforce authenticated ownership using service checks and composite foreign keys.
- Increment cart, profile and address versions when relevant data changes.
- Preserve historical order prices, addresses and preference snapshots.

## 4. Order Confirmation

Every order requires a valid server-generated confirmation ID associated with a specific user, cart version, profile version, delivery address, address version, item snapshot and total amount.

Confirmations expire after 300 seconds and can be consumed only once.

Orders above INR 2,000 require additional explicit confirmation.

The order service must revalidate current dietary restrictions, allergens, availability, prices, budget and authorization before committing an order.

A preview ID alone is not proof of human approval. Explicit user authorization must be handled by the relevant client and confirmation protocol.

## 5. Order Lifecycle

PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED

CANCELLED is a terminal state.

The initial cancellation policy permits cancellation from PLACED and ACCEPTED states.

Order status changes and event-history records must be committed atomically.

## 6. Transaction Management

Order placement must atomically create the order, persist order items, consume the confirmation, convert the cart and create the initial order event.

Database row locking, resource versions and unique constraints prevent duplicate placement and concurrent state corruption.

## 7. Dataset Ingestion

The supplied JSON files are the canonical ingestion source.

Expected catalogue population:

- 7 allergens.
- 120 restaurants.
- 3,000 dishes.
- Dish allergen associations derived from the source dataset.

CSV files are retained for consistency validation. Evaluation intents remain external JSON inputs for the evaluation runner.

Dataset ingestion must be transactional, validated and repeatable.

## 8. Initial Application Policies

- Default budget: INR 500.
- High-value confirmation threshold: INR 2,000.
- Confirmation lifetime: 300 seconds.
- Maximum quantity per dish: 100.
- Currency: INR.
- Initial delivery fee: zero.
- Delivery ETA: maximum dish preparation time plus estimated geographic travel time.
- Restaurant availability: authoritative dataset is_open flag.

These policies may be refined through controlled implementation changes.

## 9. Schema Management

Alembic is responsible for schema creation and versioned migrations.

Application startup must not silently create or modify the database schema.

The existing PostgreSQL Docker volume must be preserved.

## 10. Security and Limitations

The database supports deterministic food safety, user isolation and confirmation state. Service-layer authorization and transaction validation remain mandatory.

Dataset allergen metadata cannot establish the absence of undeclared allergens or cross-contamination.

The schema is a design baseline and must be verified through migration, constraint, ingestion and integration tests before being considered implemented.