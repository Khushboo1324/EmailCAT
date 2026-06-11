# EmailCAT

EmailCAT is a production-minded inbox assistant that ingests Gmail messages, classifies them with LLM support, and suggests draft replies for messages that need attention. The project is split into a FastAPI backend, a React + Vite frontend, and a background worker pipeline (to be added) for Gmail sync and LLM orchestration.

## Repository Layout

```
.
├── backend/          # FastAPI service, database models, worker entrypoints
├── frontend/         # React + Vite single-page application
└── docs/             # Architectural notes and roadmap
```

Additional planning lives in `docs/roadmap.md`.

## Getting Started

1. **Clone and prepare environment**
   ```bash
   git clone <repo>
   cd EmailCAT
   cp .env.example .env
   ```

2. **Backend (FastAPI)**
   ```bash
   cd backend
   poetry install
   poetry run uvicorn app.main:app --reload
   ```

3. **Frontend (React)**
   ```bash
   npm install --prefix frontend
   npm run frontend:dev
   ```

4. Open `http://localhost:5173` to explore the UI. The current build uses stub data until the Gmail + LLM flows are implemented.

## Key Capabilities (Planned)

- Google OAuth onboarding with secure refresh-token storage.
- Gmail ingestion pipeline with incremental sync and deduplication.
- LLM-assisted message classification, confidence scoring, and audit trails.
- Reply suggestion generator with copy-to-clipboard and feedback loop.
- Dashboard experience with category breakdowns, sync status, and settings.
- Observability, testing, and deployment automation for production readiness.

## Environment Variables

Environment variables use the `EMAILCAT_` prefix. See `.env.example` for the full list (OAuth, database, Redis, encryption keys, LLM provider configuration).

## Contributing

Issues and feature ideas are welcome. Please open a discussion before major architectural changes.

## License

MIT (update as needed).
