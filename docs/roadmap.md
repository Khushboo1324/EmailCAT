# EmailCAT — Implementation Roadmap

This document tracks the work required to evolve EmailCAT into a production-ready email classification and reply suggestion platform backed by FastAPI, a background worker, and a React frontend.

## Phase 0 — Foundations

- Finalize requirements, personas, and success metrics (MVP vs. production scope).
- Replace the legacy Express server with a FastAPI service skeleton.
- Bootstrap a React client (Vite + TypeScript) and shared component system.
- Introduce a mono-repo structure (`backend/`, `frontend/`, `infra/`, `docs/`).

## Phase 1 — Authentication & Data Model

- Implement Google OAuth 2.0 flow (PKCE) in the frontend; FastAPI endpoints exchange code for tokens and persist encrypted refresh tokens (Postgres + SQLAlchemy).
- Model entities: `User`, `GmailAccount`, `Message`, `Category`, `ReplySuggestion`, `LLMCall`, `Feedback`.
- Set up Alembic migrations, seed categories, and establish repository/service layers.
- Add secure secrets management and configuration (Pydantic settings, dotenv for local).

## Phase 2 — Message Ingestion Pipeline

- Build a worker service (Celery or RQ + Redis) for polling Gmail API or handling push notifications.
- Implement incremental sync using history IDs; ensure idempotent message storage keyed by Gmail message ID.
- Normalize required fields (sender, recipients, subject, snippet, payload hash, thread ID).
- Expose sync status APIs and WebSocket or SSE channel for frontend live updates.

## Phase 3 — Classification & Reply Suggestions

- Wrap LLM interactions behind a service abstraction with prompt templates, guardrails, and timeout/retry logic.
- Run initial rule-based heuristics; escalate to LLM when confidence is low.
- Persist classification results, model version, and prompt/response audit records.
- Generate reply suggestions for replyable messages; expose endpoints to retrieve, accept, edit, or regenerate suggestions.
- Capture user feedback (useful, edited, rejected) to drive continuous improvement datasets.

## Phase 4 — Frontend Experience

- Build dashboard views: inbox with filters, categories, and sync status indicators.
- Provide message detail pane showing classification, reply suggestion with copy button, and feedback controls.
- Add settings pages for OAuth account management, notification preferences, and category customization.
- Offer admin tools for reviewing LLM outputs, correcting categories, and exporting labeled data.

## Phase 5 — Reliability, Security, and Observability

- Enforce OAuth scope minimization, token encryption, and role-based access controls.
- Implement structured logging, tracing (OpenTelemetry), metrics (Prometheus), and alerting hooks.
- Create automated test suites: unit tests, integration tests for OAuth + Gmail sync, contract tests for LLM service, and snapshot tests for prompts.
- Configure CI/CD (GitHub Actions) with linting, type checks, tests, Docker builds, and staged deployments.
- Document operational runbooks, SLOs/SLIs, backup/restore plans, and incident response procedures.

## Phase 6 — Launch Readiness

- Polish documentation: architecture diagram, API references, frontend component guide, deployment instructions.
- Prepare demo assets (screenshots, walkthrough video).
- Gather user feedback from pilot testers and iterate on UX/performance hotspots.
- Plan iterative roadmap for personalization, analytics, and integrations post MVP.

