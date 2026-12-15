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

## Unresolved decisions

- Which market-data provider(s), instruments, quote conventions, historical depth, refresh latency, commercial use, redistribution rights, and retention terms are acceptable?
- What signal lifecycle states and approval permissions are required? Can an AI candidate ever be auto-approved? Current requirement says published signals require human approval; any change requires explicit decision.
- Exact entry/exit modeling, price event ordering, spread handling, candle ambiguity policy, data-gap thresholds, partial target allocation, stop/target same-time precedence, expiry/cancellation interaction, and indeterminate outcome states.
- Definitions for win rate denominator, risk/reward, initial risk, weighted-R weights, costs/slippage, aggregation windows, and corrections after new licensed evidence.
- Risk models, constraints, defaults, suitability/disclosure, and instrument precision/contract-size handling.
- AI provider/model, approved inputs, retention/privacy, output controls, user disclosure, and evaluation criteria.
- Zimbabwean/international payment providers, currencies, fees, settlement, taxes, refunds, subscriptions, chargebacks, compliance, and entitlement policy.
- Account verification, authorization matrix, JWT lifetimes/revocation, MFA, account recovery, API rate limits, hosting, backup, observability, and data retention.

## Implementation status

Starter files exist, but runtime, provider integrations, and CI have not been verified. First work item: get the independent backend running and record the tested environment and results.
