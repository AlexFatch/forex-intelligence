# Forex Intelligence — API Design

This is an initial contract direction. It does not claim that these endpoints or workflows are implemented. OpenAPI is the published contract and must match tested behavior.

## Conventions

- Prefix product endpoints with `/api/v1/`.
- JSON request/response bodies, consistent validation errors, pagination for collections, and timezone-aware ISO-8601 timestamps.
- JWT authentication belongs solely to this application. Exact token lifetime, refresh rotation/revocation, MFA, and account recovery policy remain to be decided and security-reviewed.
- Keep provider credentials and secrets out of API payloads and logs.

## Resource groups (planned)

- `/auth/`: token issue/refresh and product-local account/session operations.
- `/instruments/`: instrument list/detail and management permissions.
- `/market-data/`: licensed observation status and permitted data access; do not expose data beyond contractual rights.
- `/signals/`: candidate creation, review/approval, publication, detail, revision history, expiry, and cancellation.
- `/analysis/`: request/retrieve AI-assisted analysis with source/provenance and limitations.
- `/verification/`: enqueue/status/history of deterministic verification runs and evidence references.
- `/analytics/`: aggregate win rate, risk/reward, and weighted R with cohort and methodology metadata.
- `/risk/`: risk configuration and deterministic assessment.

## Contract rules

A response must distinguish `AI candidate` from `human-approved published` states and identify author/source. Mutating published terms creates an immutable new revision. Verification responses expose result certainty, price-side convention, source/time coverage, and limitations. Missing/ambiguous ticks, gaps, partial targets, stop losses, expiry, and cancellation must be represented explicitly. The API must not return a model-generated profitability decision as if it were verification.

Detailed status values, permissions, payload schemas, idempotency keys, pagination, filtering, rate limits, and error codes remain open until domain rules are agreed. Add contract tests as endpoints are implemented.
