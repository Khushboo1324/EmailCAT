from fastapi import FastAPI

from app.api.routes import router as api_router
from app.core.config import Settings, get_settings
from app.core.db import Base, engine


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or get_settings()
    app = FastAPI(
        title="EmailCAT API",
        version="0.1.0",
        description="APIs for email categorization and reply suggestions.",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.state.settings = config
    # For the current development setup, auto-create tables.
    Base.metadata.create_all(bind=engine)
    app.include_router(api_router, prefix="/api")

    @app.get("/api/status", tags=["health"])
    def status() -> dict[str, str]:
        return {"status": "ok", "environment": config.environment}

    return app


app = create_app()
