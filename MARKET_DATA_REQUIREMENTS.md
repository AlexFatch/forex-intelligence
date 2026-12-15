# Market Data Provider Requirements

**Status:** Provider not selected. This document defines the evidence required to compare providers; it does not claim any integration or licence is in place.

## Product needs

Forex Intelligence needs provider data to support a watchlist and market overview, historical charting, AI analysis inputs, and later deterministic signal verification. These uses have different latency, history, and commercial-rights requirements. A provider is acceptable only when its contract explicitly permits each intended use.

The first delivery should stay provider-neutral. Provider-specific SDKs and credentials belong behind an adapter in the Forex Intelligence backend. No provider response is to be treated as a trade fill or broker execution unless the source and agreement establish that meaning.

## Required evidence before selection

For each candidate, record a source URL or contract reference and an answer for every item below. Mark unknowns as unresolved; do not infer a right or capability from a marketing page.

| Area | Evidence required |
| --- | --- |
| Commercial rights | Explicit permission for commercial internal use, storage, historical analysis, AI processing, and display to paying/non-paying users as applicable. |
| Redistribution | Whether bid/ask quotes, derived prices, charts, alerts, and delayed data may be shown to end users; attribution and display restrictions. |
| Retention | Permitted storage duration, archival rights, deletion obligations on termination, and whether derived records may be retained. |
| Coverage | Required currency pairs, quote types, trading sessions, holidays, and any instrument/provider symbol mapping requirements. |
| Price semantics | Bid/ask availability, quote convention, source venue/aggregation method, timestamp semantics, precision, and whether values are indicative, executable-side, or delayed. |
| Live delivery | Streaming or polling options, expected update behavior, documented latency, rate limits, connection limits, retry guidance, and outage status reporting. |
| Historical data | Tick and/or bar availability, bid/ask availability at each granularity, lookback depth, pagination, corrections, and licensing for retained history. |
| Quality | Sequence numbers or event IDs, duplicate/replay behavior, gaps, out-of-order events, stale-data indicators, corrections, and documented handling of market closure. |
| Reliability | Published service levels, support path, incident history/status page, and rate-limit behavior. |
| Security and operations | Authentication method, secret rotation, IP restrictions, regional/data-processing terms, sandbox availability, and production onboarding. |
| Cost and exit | Fees, minimum commitments, overage rules, trial terms, termination rights, and a practical migration/export path. |

## Acceptance gates

Do not connect a provider to production until all gates pass:

1. Commercial and redistribution rights have been reviewed for the exact product features and customer audience.
2. The provider can supply price sides and semantics suitable for the intended feature. Signal verification specifically requires the correct executable-side evidence: BUY entry ask/exits bid; SELL entry bid/exits ask, subject to documented provider conventions.
3. Historical and live-feed rights, retention, and any user display restrictions are understood and recorded.
4. Instrument mappings, timestamp semantics, precision, gaps, corrections, and replay behavior can be normalized without losing source evidence.
5. Cost, operational limits, service behavior, and vendor exit options fit the MVP.
6. A non-production credential and test dataset are obtained through the provider's authorized process. Credentials are stored outside source control.

## Proposed provider-neutral data boundary

The adapter boundary should expose normalized observations while preserving the original provider identity and source values. A normalized observation is expected to carry, at minimum:

- Forex instrument and provider-specific symbol mapping.
- Decimal bid and ask values, preserving provider precision; reject float-based financial inputs.
- Provider event time and application receive time, both timezone-aware.
- Provider identifier, source event/sequence identifier when available, and documented quote convention.
- Data kind and granularity (for example quote/tick or bar) so unlike records cannot be confused.
- Quality/provenance flags for stale, delayed, corrected, replayed, or incomplete data.

These fields are a design requirement, not an implemented schema. Preserve source evidence needed to reproduce normalization and verification. Deduplicate retries idempotently; surface gaps and stale data rather than fabricating, interpolating, or silently carrying prices forward. Never convert a bar into tick-level execution evidence.

The ingestion path should be isolated behind an adapter and application service. Provider credentials must not be returned by API endpoints or written to logs. Retry policy must distinguish transient errors from invalid credentials, denied licensing, malformed payloads, and permanent instrument mapping failures. Feed health should be visible to operators before client-facing live-price claims are made.

## Evaluation record template

For each provider under consideration, capture:

- Provider and product/plan name; review date; reviewer.
- Evidence links or contract references for licensing and each capability above.
- Supported instruments and provider symbol mappings.
- Price types, conventions, timestamp semantics, granularity, historical depth, and observed test limitations.
- Commercial use, display, redistribution, AI-processing, and retention terms.
- Service limits, reliability commitments, total estimated cost, and onboarding requirements.
- Open questions, risk owner, and a decision: accept for a named use, reject, or defer.

No provider evaluation or licence approval has been completed yet.
