# Architecture

## Boundaries
This repository owns the Forex Intelligence product and deploys independently. It has its own Django REST API, React web client, Flutter mobile client, PostgreSQL database, Redis broker/cache, and Celery workers. No code or database is shared with Forex Academy.

## Backend
The API is a modular Django project. Domain apps are organized around signals, market analysis, verification, analytics, and risk. DRF exposes versioned endpoints; drf-spectacular generates OpenAPI. JWT access/refresh tokens are handled with Simple JWT and rotation enabled. Celery tasks use Redis and must be idempotent.

## Data and safety
PostgreSQL is the system of record. Signal lifecycle and verification events should be auditable. Risk calculations should be deterministic, documented, and tested before being used for decisions. External market-data and AI providers are adapters configured through environment variables; no provider credentials are included.

## Clients and operations
React + TypeScript (Vite) and Flutter consume the API. Docker Compose runs local API, web, PostgreSQL, Redis, and a Celery worker. Production deployments should use managed secrets, TLS, backups, migrations, health checks, and monitored task queues.
