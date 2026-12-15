# Forex Intelligence — Database Design

This document distinguishes the implemented Phase 2 schema from planned entities. The tables described below are in the Forex Intelligence-owned database; market-data ingestion and verification tables remain conceptual and have not been implemented.

## Development and CI database

PostgreSQL is the only supported Django database for local development and CI. The GitHub Actions backend job starts a PostgreSQL 16 service, applies migrations, runs Django checks and OpenAPI validation, then runs pytest against that same service. Local backend checks and tests must use a PostgreSQL instance configured through `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT`; there is no SQLite CI/test fallback.

## Implemented entities

- **InstrumentCategory:** unique slug, display name, and whether the category requires a currency pair. A data row seeds the `forex` category; administrators can add later categories without changing a Python enum.
- **Instrument:** symbol (case-insensitive unique), display name, category, optional base/quote currency, decimal pip size, decimal price precision (0–12), active status, and timestamps. Forex symbols are canonical concatenated currency codes (for example `EURUSD`); non-FX categories may omit currency codes.
- **Signal:** stable logical identity, origin (`human`, `ai`, `hybrid`), current status, creator, current revision, approved revision, and timestamps.
- **SignalRevision:** immutable sequential revision for a signal, instrument, BUY/SELL direction, market/pending type, decimal entry and optional paired range, decimal stop loss, required expiry, author, and creation time. `(signal, revision_number)` is unique.
- **TakeProfitTarget:** immutable ordered target rows attached to one revision. Position is one-based and unique within that revision.
- **SignalReview:** immutable approval/rejection decision, reviewer, revision, reason, and timestamp.
- **SignalEvent:** immutable lifecycle event with revision, event type, from/to statuses, actor (nullable for system expiry), reason, metadata, and timestamp.

Prices use `DecimalField(max_digits=24, decimal_places=12)` and are validated against the associated instrument's declared precision. Application validation requires Decimal instances; float inputs are rejected. Database constraints also enforce positive prices and valid paired ranges.

Once referenced by a signal revision, an instrument's symbol, category, currencies, pip size, and price precision cannot be changed through the instrument service/API. Create a new instrument and deactivate the old one to preserve the meaning of historical signal prices.

## Planned entities

- **User / Role:** identity uses this product's Django auth database and model permissions. No Academy identity sharing.
- **ProviderSymbolMapping / MarketDataProvider / LicenseRecord:** provider aliases, commercial rights, and provenance are not implemented. Verify licensing before selecting or ingesting a source; see `MARKET_DATA_REQUIREMENTS.md`.
- **PriceObservation:** instrument, provider, provider event identity, observation/event time, received time, Decimal bid and ask, data kind/granularity, source convention, quality flags, and provenance. Retention depends on licensed rights.
- **VerificationRun / VerificationEvent:** immutable evaluator version, revision evaluated, price-data references, bid/ask convention, event ordering, calculation inputs, outcome/uncertainty state, reasons, and timestamps.
- **PartialExit / OutcomeLeg:** ordered partial take-profit or stop/exit events, quantity/fraction, executable price and evidence, and realized R contribution. Exact aggregation policy is open.
- **RiskConfiguration / RiskAssessment:** versioned user/system constraints and deterministic assessment inputs/outputs.
- **AnalysisRecord:** AI analysis, model/provider/version, time, input snapshot/source references, and disclosure. It is not an outcome authority.
- **PaymentCustomer / Entitlement / PaymentEvent:** provider-neutral references and auditable payment/entitlement events after provider and legal requirements are decided; avoid raw payment credentials.

## Integrity and indexing

Foreign keys protect instruments, revisions, and audit history from hard deletion. Revision, target, review, and event model APIs reject updates and deletes; changes to signal terms use a new revision. Lifecycle status is mutable on the logical signal while each transition is appended as an event. Store timestamps with timezone. Use decimal-safe numeric types for prices, quantities, and R values; do not use binary floating-point for financial decisions.

## Open schema decisions

Provider symbol mapping, market-data licensing/provenance, provider-specific quote and timestamp semantics, the tick/bar storage policy, verification, partial take-profit allocation, partial fills, same-time stop/target precedence, outcome vocabulary, R denominator, weighted-R weighting, and data retention remain unresolved and unimplemented. See `DECISIONS.md` and `MARKET_DATA_REQUIREMENTS.md`.
