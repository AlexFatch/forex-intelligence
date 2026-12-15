# Forex Intelligence

A forex intelligence platform for human and AI-assisted signals, market analysis, verification, performance analytics, and risk management.

## Architecture

See [docs/architecture.md](docs/architecture.md). The application is an independent repository with its own Django REST API, React web client, Flutter mobile client, PostgreSQL database, Redis/Celery queue, and CI.

## Development setup

Requirements: Docker Engine with Compose, or Python 3.12+, Node.js 20+, npm, Flutter stable, and a local PostgreSQL/Redis if running services outside Compose.

1. Copy `.env.example` to `.env` and replace the local-only values. Do not commit `.env`.
2. Start the complete local stack: `docker compose up --build`. API: <http://localhost:8000>; web: <http://localhost:5173>.
3. API schema is available at `/api/schema/` and Swagger UI at `/api/docs/`.
4. For backend development without Docker: `cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && python manage.py migrate && python manage.py runserver`.
5. For web development: `cd web && npm install && npm run dev`.
6. For mobile development: `cd mobile && flutter pub get && flutter run` (configure the API base URL for your device/emulator).

The mobile client and web client are independent clients of this product's API. No external market-data or AI credentials are bundled.

## Checks

Backend checks: `cd backend && pytest` and `python manage.py check`. Web checks: `cd web && npm run build`. Mobile checks: `cd mobile && flutter analyze && flutter test`. CI runs these checks on pushes and pull requests.
## Project context and design documents

- [Agent instructions](AGENTS.md)
- [Project context](PROJECT_CONTEXT.md)
- [Architecture](ARCHITECTURE.md)
- [Database design](DATABASE_DESIGN.md)
- [API design](API_DESIGN.md)
- [Development roadmap](DEVELOPMENT_ROADMAP.md)
- [Decisions and open questions](DECISIONS.md)

These are planning and context documents; they do not indicate that planned features or integrations are implemented.
