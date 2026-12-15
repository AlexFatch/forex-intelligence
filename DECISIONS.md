# Forex Intelligence — Decisions and Open Questions

Record accepted requirements separately from unresolved choices. New decisions should include status, date, rationale, and affected documents. No unresolved item below should be silently converted into product behavior.

## Accepted requirements

- Independent product repository, backend, PostgreSQL database, authentication, credentials, and deployment.
- Python/Django/DRF modular monolith; React/TypeScript; Flutter; Redis/Celery; JWT; Docker; OpenAPI; automated tests and GitHub Actions; API prefix `/api/v1/`.
- Support human, AI-generated, and hybrid signals, with AI candidates distinct from human-approved published signals.
- AI-powered market analysis is advisory; deterministic code and auditable evidence determine signal outcomes. An LLM never decides profitability.
- Verification uses actual executable-side pricing: BUY entry ask/exits bid; SELL entry bid/exits ask, subject to provider conventions.
- Preserve immutable revisions and auditable verification history. Address ambiguous candles, missing ticks, gaps, partial take-profits, stop losses, expiry, and cancellation honestly.
- Analytics include win rate, risk/reward, and weighted R. Include risk and instrument management.
- Market data must be paid/licensed and commercial rights verified before use. Payment integration should abstract providers for Zimbabwean and international customers.

## Phase 2 implementation decisions

- Instruments use a data-backed category table, not a closed asset-class enum. The seeded `forex` category requires three-letter base/quote codes and canonical concatenated pair symbols; categories can be extended later. Symbols are case-insensitively unique. Instruments are deactivated rather than deleted.
- Once signal revisions reference an instrument, its symbol, category, currencies, pip size, and precision are immutable; create a new instrument and deactivate the former one to preserve historical price meaning.
- Prices are stored as decimals with up to 12 fractional places and validated against each instrument's declared precision. Float values are rejected by signal domain validation.
- Every signal revision requires an explicit future expiry and at least one take-profit target. Entry range bounds must be supplied together and contain the entry. For BUY, the stop is below the lowest entry and targets are above the highest entry in ascending order; SELL rules are reversed. These are structural validation rules, not execution or profitability calculations.
- Human-origin signals start as drafts; AI and hybrid origins start as candidates. All origins use submission → human review → approval → explicit publication. Review and publish are separate Django permissions; reviewers cannot review the revision they authored. Rejection and cancellation are terminal and require reasons.
- Signal revisions, targets, reviews, and events are append-only through model APIs. A correction creates a new revision and restarts review from the origin's initial state; prior publication events remain in history. Expiry is driven by the deterministic expiry service, Celery task, or management command; lifecycle actions also check expiry before progressing. A production scheduler is still required.
- Role grants use Django model permissions assigned to Django groups; no custom identity system was introduced.
- AI origin can be recorded as candidate metadata, but no AI generation or market-data integration is implemented. The API does not invent quotes or determine profitability.

## Unresolved decisions

- Which market-data provider/product and instruments are acceptable? Resolve quote conventions, timestamp semantics, historical depth/granularity, refresh latency, commercial use, redistribution/display rights, AI-processing rights, and retention terms against `MARKET_DATA_REQUIREMENTS.md` before integration.
- Should the initial market-data MVP store quote/tick observations, bid/ask bars, or both? What history retention and correction model does the selected contract allow?
- What signal lifecycle states and approval permissions are required? Can an AI candidate ever be auto-approved? Current requirement says published signals require human approval; any change requires explicit decision.
- Exact entry/exit modeling, price event ordering, spread handling, candle ambiguity policy, data-gap thresholds, partial target allocation, stop/target same-time precedence, expiry/cancellation interaction, and indeterminate outcome states.
- Definitions for win rate denominator, risk/reward, initial risk, weighted-R weights, costs/slippage, aggregation windows, and corrections after new licensed evidence.
- Risk models, constraints, defaults, suitability/disclosure, and instrument precision/contract-size handling.
- AI provider/model, approved inputs, retention/privacy, output controls, user disclosure, and evaluation criteria.
- Zimbabwean/international payment providers, currencies, fees, settlement, taxes, refunds, subscriptions, chargebacks, compliance, and entitlement policy.
- Account verification, authorization matrix, JWT lifetimes/revocation, MFA, account recovery, API rate limits, hosting, backup, observability, and data retention.

## Implementation status

The Phase 2 instrument and signal lifecycle slice is implemented with migrations and automated tests. The GitHub Actions backend job is configured to use PostgreSQL 16, apply migrations, and run Django checks, OpenAPI validation, and pytest against PostgreSQL. PostgreSQL execution remains to be verified by a successful CI run. Licensed market-data selection/ingestion, provider symbol mappings, AI generation/analysis, verification, analytics, risk, and payments remain unimplemented.

## Market data requirements (2026-12-15)

- **Decision:** document provider-neutral evaluation gates and a proposed observation boundary before selecting a provider or committing to market-data schema/API behavior.
- **Rationale:** intended commercial use, redistribution/display rights, retention, quote conventions, and product granularity depend on the provider contract and must not be assumed.
- **Affected documents:** `MARKET_DATA_REQUIREMENTS.md`, `ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DESIGN.md`, `DEVELOPMENT_ROADMAP.md`.
- **Status:** requirements documented; provider selection, licence verification, schema, adapter, and ingestion remain open.
