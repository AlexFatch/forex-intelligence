# Agent Instructions — Forex Intelligence

This is the Forex Intelligence repository. Before coding, read `PROJECT_CONTEXT.md`, `DECISIONS.md`, `ARCHITECTURE.md`, and the relevant `DATABASE_DESIGN.md` and `API_DESIGN.md` sections. Follow `DEVELOPMENT_ROADMAP.md`; the immediate milestone is successful, verified backend startup, not broad feature implementation.

## Repository boundaries

- This repository is an independent product and Git repository. Never put Academy code here or connect to Academy's database, authentication, deployment, credentials, or runtime services.
- Keep the backend a modular Django/DRF monolith. Keep domain rules out of views and external providers behind adapters.
- Do not add secrets, invented credentials, or unverified integration claims.

## Financial correctness

- Use deterministic, auditable code for prices, signal state, outcome classification, and performance calculations. An LLM must never decide if a signal was profitable.
- Preserve signal revisions and verification evidence as append-only audit history.
- Apply executable-side prices: BUY entry at ask and exit at bid; SELL entry at bid and exit at ask, subject to documented provider conventions.
- Represent missing/ambiguous market evidence honestly. Do not silently infer a favorable fill or outcome.
- Verify commercial market-data licensing before use; document provider conventions and evidence provenance.

## Engineering practice

- Expose versioned APIs under `/api/v1/` and keep OpenAPI documentation aligned with behavior.
- Add automated tests with domain changes, including boundary cases for prices and lifecycle transitions. Run checks that are relevant and report exact results; never claim a check was run when it was not.
- Update the product design documents and `DECISIONS.md` when accepted design choices or unresolved questions change.
