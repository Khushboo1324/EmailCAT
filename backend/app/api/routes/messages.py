from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps.auth import require_authenticated_user
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.models import GmailAccount, User
from app.services.gmail import GmailService, GmailServiceError

router = APIRouter(prefix="/messages", tags=["messages"])


def get_gmail_service(
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> GmailService:
    return GmailService(settings=settings, db=db)


@router.get("/snapshot")
def get_snapshot(
    current_user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
    gmail_service: GmailService = Depends(get_gmail_service),
) -> dict[str, Any]:
    account = (
        db.query(GmailAccount)
        .filter(GmailAccount.user_id == current_user.id)
        .order_by(GmailAccount.created_at.desc())
        .first()
    )

    if account is None:
        return {
            "syncing": False,
            "lastSyncedAt": datetime.now(timezone.utc).isoformat(),
            "messages": [],
        }

    try:
        messages = gmail_service.fetch_recent_messages(account)
    except GmailServiceError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    return {
        "syncing": False,
        "lastSyncedAt": datetime.now(timezone.utc).isoformat(),
        "messages": messages,
    }
