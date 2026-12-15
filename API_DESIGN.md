# Forex Intelligence — API Design

OpenAPI is the API contract. The endpoints marked implemented below are served by the Django backend; other resource groups remain planned.

## Conventions

- Product endpoints use `/api/v1/`.
- JSON request/response bodies, consistent validation errors, page-number pagination (50 results per page), and timezone-aware ISO-8601 timestamps.
- JWT authentication belongs solely to this application. Exact token lifetime, refresh rotation/revocation, MFA, and account recovery policy remain to be security-reviewed.
- Keep provider credentials and secrets out of API payloads and logs.
- Prices are decimal strings, never binary floating-point values. Validation uses the instrument's `price_precision`.

## Implemented Phase 2 resources

- `GET /api/v1/instruments/`, `GET /api/v1/instruments/{id}/`: list/detail; filter lists with `?active=true|false`.
- `GET /api/v1/instrument-categories/`, `GET /api/v1/instrument-categories/{id}/`: read available categories; category administration remains in Django admin.
- `POST /api/v1/instruments/`, `PUT/PATCH /api/v1/instruments/{id}/`: create/update (no hard delete); category is a category slug.
- `GET /api/v1/signals/`, `GET /api/v1/signals/{id}/`: list/detail; filter with `instrument` (database ID or canonical symbol), `direction`, `origin`, and `status`.
- `POST /api/v1/signals/`: create a human draft or AI/hybrid candidate. The origin field is provenance metadata; this endpoint does not generate AI signals.
- `POST /api/v1/signals/{id}/submit/`, `/approve/`, `/reject/`, `/publish/`, `/cancel/`: lifecycle actions. Rejection and cancellation require a reason; approval reason is optional.
- `GET/POST /api/v1/signals/{id}/revisions/`: read revision history or append a corrected terms revision.
- `GET /api/v1/signals/{id}/events/`, `/reviews/`: auditable lifecycle and review histories.

Every revision requires a future expiry and at least one take-profit target. Entry range bounds must be supplied together and contain the entry. Target arrays are ordered nearest-to-farthest for the signal direction. These validations describe signal terms only; they do not represent fills or market verification.

## Permissions and workflow

All instrument and signal endpoints require JWT authentication and Django model permissions. Grant roles by assigning permissions to Django groups:

- Instrument reader: `instruments.view_instrument`; instrument manager: `instruments.add_instrument` and `instruments.change_instrument`.
- Instrument category reader: `instruments.view_instrumentcategory`.
- Signal author: `signals.add_signal`, `signals.submit_signal`, `signals.revise_signal`; add `signals.cancel_signal` to permit cancellation.
- Signal reviewer: `signals.review_signal`; signal publisher: `signals.publish_signal`; readers need `signals.view_signal`.

The same actor cannot review a revision they authored. Review approval and publication are separate permissioned actions. Every origin must be submitted for human review, approved, then explicitly published. AI/hybrid candidates cannot skip those states.

## Planned resource groups

- `/market-data/`: feed health and permitted observation access, only where the licence allows customer display. Provider selection, licence review, schema, and endpoints are not implemented. Provider evaluation gates are in `MARKET_DATA_REQUIREMENTS.md`.
- `/analysis/`: AI-assisted analysis with source/provenance and limitations.
- `/verification/`: deterministic verification runs and evidence references.
- `/analytics/`: win rate, risk/reward, and weighted R with methodology metadata.
- `/risk/`: deterministic risk configuration and assessment.

Expiry processing is provided by the Celery task and `python manage.py expire_due_signals`; an operational scheduler must invoke one periodically. Production rate limits and error policy remain open. Contract and permission tests cover the implemented endpoints.
