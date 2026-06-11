# EmailCAT Backend

FastAPI service responsible for authentication, Gmail ingestion, LLM-driven classification, and reply suggestions.

## Quick Start (Local)

1. Create a Python 3.11 virtual environment and activate it.
2. Install dependencies with `poetry install` (or generate a requirements file via `poetry export`).
3. Copy `.env.example` to `.env` and fill in secrets (Google OAuth client, database URL, Redis URL, encryption keys).
4. Run database migrations with Alembic.
5. Start the application:
   ```bash
   uvicorn app.main:app --reload
   ```

## Project Structure

- `app/core` — configuration, logging, security helpers.
- `app/api` — route definitions and dependencies.
- `app/models` — SQLAlchemy models and Pydantic schemas.
- `app/services` — Gmail, LLM, and worker orchestration logic.
- `tests` — pytest suite.

## Roadmap

- OAuth + token storage
- Gmail sync worker (RQ)
- Classification + reply suggestion services
- Observability integrations
