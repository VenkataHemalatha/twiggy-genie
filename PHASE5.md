# Phase 5 — Deterministic commerce safety

- Dietary compatibility and declared-allergen checks fail closed on unknown safety metadata. Existing preference validation resolves canonical allergen codes against the catalogue; unsupported codes are rejected.
- Catalogue projections use explicit field allowlists. Raw restaurant descriptions remain in PostgreSQL and are not exposed by commerce endpoints. Names and other text still constitute untrusted data, not instructions.
- Cart additions, quantity increases, preview and placement enforce restrictions in backend code. Existing explicit budget, availability, ownership, expiry, snapshot, high-value and idempotency checks remain in force. Address identity and version are checked explicitly at checkout.
- Commerce rejection responses retain the existing HTTP status and string `detail`, with an `X-Safety-Code` header for machine consumers. Logs contain only static codes and HTTP status; they are not a durable audit database.
- Typed response models document all commerce routes. Money arithmetic remains Decimal internally; numeric JSON output is retained for commerce totals. Nested address fields use the existing address schema.
- No new database migration or dependency is required.

## Boundaries

The dataset declares allergens; absence of a declaration does not establish absence of cross-contamination. Default budget is advisory; explicit cart budget is enforced. The fixed INR 2,000 threshold matches the database constraint. Existing REST approval is a strict client-provided boolean, not independent proof of human consent. MCP and Genie must not generate approval on the user's behalf; actual user-turn/approval handling and adversarial model evaluation belong to the MCP and agent phases. Catalogue field isolation is not a guarantee against all prompt injections. Logs are operational warnings, not a tamper-proof audit trail.

## Validation

Run the existing regression plus `tests/test_safety_policy.py`. The new tests exercise the diet matrix, all seven allergens, unknown metadata, catalogue projections, audit redaction, API enforcement, preference changes, tampered approval inputs and OpenAPI response typing. Record actual results after running locally.
