# Forex Intelligence — Architecture

## System shape

Use an independently deployable modular monolith. Django/DRF is the API and domain boundary; PostgreSQL is its system of record; Redis supports Celery task brokering and suitable ephemeral/cache workloads. React/TypeScript web and Flutter mobile clients consume the same versioned product API. OpenAPI describes the API. No service or database is shared with Forex Academy.

## Suggested module boundaries

- **Identity/access:** local users, roles/permissions, JWT session lifecycle.
- **Instruments/market data:** instrument metadata, provider adapters, source/licensing metadata, normalized bid/ask observations and ingestion status.
- **Signals:** human and AI candidate creation, hybrid review, publication, lifecycle, revision history, expiry/cancellation.
- **Analysis:** AI-assisted market commentary and its input/source provenance; analysis does not certify trade outcomes.
- **Verification:** deterministic evaluation against executable-side price observations, evidence capture and auditable outcome events.
- **Risk:** deterministic risk calculations and configured controls.
- **Analytics:** derived metrics from verified outcomes, including win rate, risk/reward, and weighted R.
- **Billing integration:** provider-neutral interfaces only after commercial requirements and providers are selected.

These are domain boundaries, not a mandate to create every Django app at once. Keep modules in one backend deployment until measured needs justify extraction.

## Implemented core domain

The backend currently has `instruments` and `signals` Django apps. Instrument categories are data-driven so later asset classes do not require extending a fixed enum. Forex instruments are normalized currency pairs with currency codes, pip size, price precision, and active state. Signal terms are stored in immutable numbered revisions; take-profit targets are ordered child rows. The logical signal tracks its current revision and current workflow state. Review records and lifecycle events preserve actor, reason, revision, state transition, and timestamp.

Signal commands live in domain services and enforce Django model permissions as well as API permissions. AI and hybrid origins begin as candidate states; every signal must pass review and explicit publication. Reviewers cannot review their own revision. A scheduled invocation of the `expire_due_signals` Celery task or management command moves due live signals to expired; lifecycle actions also recheck expiry so delayed scheduling cannot publish an expired signal. Production scheduling is not yet configured.

## Data and event flow

1. A user or approved AI workflow creates a candidate with provenance and source type.
2. A human review action may approve and publish it. The system retains the distinction between candidate and published signal.
3. Licensed market observations are ingested with provider, instrument, timestamp, bid/ask, convention, and quality metadata.
4. A deterministic verification service evaluates lifecycle events against executable-side prices and records its algorithm version and evidence.
5. Analytics derive results from immutable signal revisions and verification history; recomputation must be reproducible.
6. Celery handles retryable ingestion/analysis tasks with idempotency and explicit failure states. It must not convert missing evidence into success.

For the implemented Phase 2 lifecycle, expiry processing selects signals by their current revision's expiry and emits an immutable event. It creates no price observations, fills, or profitability outcomes.

## Trust and audit

Use append-only revisions/events for published signal changes and verification history. Keep AI-generated prose separate from deterministic state transitions and calculations. Record who/what acted, when, applicable model/provider/version, and source references. Protect credentials through environment/secret management; no credentials belong in the repository.

## Integrations and operations

Provider adapters isolate market-data, AI, and payment vendors. Market-data use is blocked until commercial licensing is verified. Provider conventions must be normalized without losing original evidence. Payment provider selection and authentication policy details remain unresolved. Local Docker Compose is for development; production topology, hosting, backups, observability, scaling and secret storage are open operational decisions.

Market-data provider selection must follow the evidence and acceptance gates in `MARKET_DATA_REQUIREMENTS.md`. The intended boundary is an adapter that yields normalized, Decimal bid/ask observations while preserving provider symbol, event/receive timestamps, convention, event identity, and quality metadata. A quote, bar, or indicative price must not be represented as an execution. Ingestion must report gaps and stale data; it must not invent or silently carry prices forward. This contract is a design requirement only; no feed adapter or market-data models are implemented yet.

## Failure behavior

Unavailable, stale, gapped, or ambiguous price evidence must be surfaced as a verification limitation and must not yield a fabricated profitable/unprofitable result. Background task retries must not duplicate immutable events. API failures must not turn an AI suggestion into an approved signal.
