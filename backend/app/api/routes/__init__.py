from fastapi import APIRouter

from app.api.routes import auth, health, messages

router = APIRouter()
router.include_router(health.router, tags=["health"], prefix="/health")
router.include_router(auth.router)
router.include_router(messages.router)
