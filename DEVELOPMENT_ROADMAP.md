# Forex Intelligence — Development Roadmap

## Phase 1 — Foundation (first milestone)

Run and verify the independent Django backend and PostgreSQL setup; migrations; product-local JWT authentication; health endpoint; versioned API and OpenAPI; Docker development workflow; baseline tests and CI. Record actual checks. Do not claim startup/integration success without running it.

## Phase 2 — Core features

**Implemented slice:** instrument categories and Forex pair management; human/AI/hybrid-origin signal drafts/candidates; Decimal-based term validation; approval, publication, rejection, cancellation, expiry, revision and audit-event lifecycle; versioned authenticated APIs and tests.

**Remaining in Phase 2:** provider symbol mappings; verify commercial market-data licensing; build market-data ingestion and provenance. AI signal generation is intentionally not started; API origin metadata does not claim that a model generated a signal.

## Next slice — Market data infrastructure

1. Complete a provider evaluation against `MARKET_DATA_REQUIREMENTS.md`, including commercial use, display/redistribution, AI processing, and retention rights. Do not select from marketing claims alone.
2. Resolve feed product, required instruments, quote semantics, live latency, historical granularity/depth, correction behavior, and retention before finalizing migrations or API contracts.
3. Implement provider-neutral provider/symbol/license metadata and an append-only normalized observation model using Decimal bid/ask values and event/receive timestamps. Preserve source identity and quality flags; make ingestion idempotent and gaps observable.
4. Add an adapter and ingestion health reporting only after an authorized provider test credential and representative test data are available. Keep credentials outside source control.
5. Verify migrations, provider contract behavior, stale/gap/replay handling, API permissions, and licence-compatible display before describing live data as available.

No provider, feed credentials, live quotes, schema, or ingestion endpoint has been added in this documentation slice.

## Phase 3 — Intelligence

Add AI-assisted analysis with source/version disclosure. Build deterministic verification using executable-side prices and recorded provider conventions. Define and test treatment of ambiguous candles, missing ticks, gaps, partial take-profits, stop losses, expiry, and cancellation before publishing outcome results.

## Phase 4 — Advanced

Add reproducible performance metrics (win rate, risk/reward, weighted R), instrument and risk management, controls, and auditable reports. Agree formulas and aggregation policy before implementation.

## Phase 5 — Interfaces

**Web management slice:** the React client authenticates against the existing JWT endpoint and supports instrument management plus signal creation, filtering, lifecycle actions, immutable revisions, and event/review history. Live prices and performance remain explicitly unavailable until licensed market data and deterministic verification exist. The Flutter client remains a foundation screen.

Continue the React/TypeScript web and Flutter Android/iOS clients against the versioned API. Keep user-visible source/approval and verification uncertainty clear.

## Phase 6 — Release

Complete automated domain/API/client tests, security and licensing reviews, operational monitoring/backups, deployment configuration, and release checks. Select payment providers for Zimbabwean and international users only after requirements and provider availability/compliance are established.

At each phase, keep decisions and changes in `DECISIONS.md`, add tests for implemented domain rules, and report checks actually run.
