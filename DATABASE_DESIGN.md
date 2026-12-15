# Forex Intelligence — Database Design

This is a conceptual domain design, not a migration specification. Normalize domain data in the product's own PostgreSQL database. Exact columns, retention, partitioning, and identifiers require implementation decisions and load/licensing evidence.

## Candidate entities

- **User / Role:** product-local identity and permissions. No Academy identity sharing.
- **Instrument:** canonical instrument identifier, display/symbol metadata, precision and active status. Provider symbol mappings should be separate because aliases and conventions can vary.
- **MarketDataProvider / LicenseRecord:** provider identity, verified commercial rights, permitted markets/use/redistribution/retention, and review status. Never store provider secrets here.
- **PriceObservation:** instrument, provider, observation/event time, received time, bid, ask, source convention, quality/completeness, and provenance. Preserve enough source evidence for reproducible verification; retention depends on licensed rights.
- **Signal:** stable logical identity, instrument, direction, author/source kind (human, AI, hybrid), lifecycle state, creation time, expiry/cancellation state, and current revision pointer.
- **SignalRevision:** immutable revision number, entry/stop/target terms, author or generating workflow, rationale/source references, creation time, and optional approval/publication metadata. Corrections create a new revision.
- **SignalReview / SignalEvent:** append-only submission, approval, rejection, publication, expiry, cancellation, and other state-change evidence with actor, time, and reason.
- **VerificationRun / VerificationEvent:** immutable evaluator version, revision evaluated, price-data references, bid/ask convention, event ordering, calculation inputs, outcome/uncertainty state, reasons, and timestamps. Subsequent evidence creates a new run/event; do not overwrite past results.
- **PartialExit / OutcomeLeg:** ordered partial take-profit or stop/exit events, quantity/fraction, executable price and evidence, and realized R contribution. Exact aggregation policy is open.
- **RiskConfiguration / RiskAssessment:** versioned user/system constraints and deterministic assessment inputs/outputs.
- **AnalysisRecord:** AI analysis, model/provider/version, time, input snapshot/source references, and disclosure. It is not an outcome authority.
- **PaymentCustomer / Entitlement / PaymentEvent:** provider-neutral references and auditable entitlement/payment events once provider and legal requirements are decided; avoid raw payment credentials/card data.

## Integrity and indexing

Use foreign keys from revisions and verification to stable signal/instrument records. Enforce unique `(signal, revision_number)` and immutable revision/event semantics at the service/database boundary. Index instrument/time price queries and signal lifecycle queries based on measured workload. Store timestamps with timezone. Use decimal-safe numeric types for prices, quantities, and R values; do not use binary floating-point for financial decisions.

## Open schema decisions

Signal entry ranges, multiple take-profit allocation, partial fill handling, event precedence for same-time stop/target touches, provider tick/candle evidence, missing-data tolerance, outcome vocabulary, R denominator, weighted-R weighting, and data retention must be specified before migrations encode them. See `DECISIONS.md`.
