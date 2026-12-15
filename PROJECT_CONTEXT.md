# Forex Intelligence — Project Context

## Product

An independent forex intelligence application for human-generated, AI-generated, and hybrid trading signals; AI-powered market analysis; automated, auditable signal verification; performance analytics; risk management; and instrument management.

## Signal authorship and publication

The system must support human-authored signals, AI-generated candidates, and hybrid workflows. A machine-generated candidate must be visibly and semantically distinct from a human-approved published signal. Approval, publication, author/source, timestamps, and later revisions must be auditable. Do not imply that an AI candidate is approved merely because it exists or was generated successfully.

## Verification and financial integrity

Automated verification uses actual executable-side pricing. For a BUY, use ask for entry and bid for exits; for a SELL, use bid for entry and ask for exits, subject to the market-data provider's documented conventions. Preserve input price evidence, source, timestamps, conventions, algorithm/version, and outcome decisions. Address ambiguous candles, missing ticks, gaps, partial take-profits, stop losses, expiry, and cancellation explicitly and honestly. Where evidence cannot establish an outcome, use an indeterminate/insufficient-evidence result instead of inventing one. The detailed classification policy remains an open design item.

Signal revisions and verification history are immutable/auditable. A correction creates a new revision or event; do not rewrite history to make past signals or results appear different. Performance analytics include win rate, risk/reward, and weighted R performance, calculated deterministically from recorded lifecycle and execution evidence. An LLM never decides profitability.

## Market data, risk, and payments

Market data must be paid/licensed for intended commercial use, with licensing, redistribution, storage, and historical-data rights verified before selection or use. Instrument definitions and risk controls are first-class product concerns. Specific instruments, risk formulas, default limits, and provider choices are not yet approved.

Payment integration must use an abstraction that can support Zimbabwean and international customers. No provider, rails, fees, settlement currency, or regulatory treatment has been selected. Do not invent credentials or claim an integration works without testing.

## Clients and engineering

Independent Django REST Framework modular-monolith backend and PostgreSQL database; React/TypeScript web client; Flutter Android/iOS clients; Redis/Celery for background work; JWT authentication; Docker; OpenAPI; automated tests and GitHub Actions. API routes are versioned under `/api/v1/`. No backend, database, identity service, or deployment is shared with Forex Academy.

## Delivery status

Phase 2 instrument management and the signal authoring/review/publication lifecycle are implemented in the backend. This does not include AI generation, market-data ingestion, price verification, analytics, or risk features. CI and local backend checks/tests are configured for PostgreSQL; a successful PostgreSQL CI run is still needed to verify execution. See `DEVELOPMENT_ROADMAP.md` for remaining work.
