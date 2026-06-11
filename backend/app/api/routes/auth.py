from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from google.auth.exceptions import GoogleAuthError
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from pydantic import BaseModel, ConfigDict, Field
from oauthlib.oauth2.rfc6749.errors import InvalidGrantError
from sqlalchemy.orm import Session

from app.api.deps.auth import require_authenticated_user
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.core.security import (
    SESSION_COOKIE_MAX_AGE_SECONDS,
    SESSION_COOKIE_NAME,
    create_session_token,
    encrypt_value,
    generate_state_pair,
    verify_state_pair,
)
from app.models import GmailAccount, User

router = APIRouter(prefix="/auth", tags=["auth"])

GOOGLE_OAUTH_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]
GOOGLE_AUTH_URI = "https://accounts.google.com/o/oauth2/auth"
GOOGLE_TOKEN_URI = "https://oauth2.googleapis.com/token"

def _build_flow(settings: Settings) -> Flow:
    client_config = {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": GOOGLE_AUTH_URI,
            "token_uri": GOOGLE_TOKEN_URI,
            "redirect_uris": [settings.google_redirect_uri],
        }
    }
    return Flow.from_client_config(
        client_config=client_config,
        scopes=GOOGLE_OAUTH_SCOPES,
        redirect_uri=settings.google_redirect_uri,
    )


@router.get("/config")
def get_auth_config(settings: Settings = Depends(get_settings)) -> dict:
    configured = settings.google_client_id not in {"CHANGE_ME", "", None}  # type: ignore[arg-type]
    state: str | None = None
    state_signature: str | None = None

    if configured:
        state, state_signature = generate_state_pair(settings.encryption_key)

    return {
        "clientId": settings.google_client_id,
        "redirectUri": settings.google_redirect_uri,
        "scopes": GOOGLE_OAUTH_SCOPES,
        "configured": configured,
        "state": state,
        "stateSignature": state_signature,
    }


class OAuthCallbackPayload(BaseModel):
    code: str
    state: str
    state_signature: str = Field(..., alias="stateSignature", validation_alias="stateSignature")

    model_config = ConfigDict(populate_by_name=True)


@router.post("/callback")
def oauth_callback(
    payload: OAuthCallbackPayload,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    if settings.google_client_id in {"CHANGE_ME", "", None} or settings.google_client_secret in {"CHANGE_ME", "", None}:  # type: ignore[arg-type]
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OAuth is not configured on the server.",
        )

    if not verify_state_pair(payload.state, payload.state_signature, settings.encryption_key):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OAuth state payload.",
        )

    flow = _build_flow(settings)

    try:
        flow.fetch_token(code=payload.code)
    except (GoogleAuthError, InvalidGrantError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to exchange authorization code: {exc}",
        ) from exc

    credentials = flow.credentials

    # Fetch the user's profile so the caller can confirm identity.
    user_info: dict[str, Any] = {}
    try:
        oauth_service = build("oauth2", "v2", credentials=credentials, cache_discovery=False)
        user_info = oauth_service.userinfo().get().execute()
    except Exception as exc:  # noqa: BLE001 - we want to surface any discovery errors.
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to fetch Google user profile: {exc}",
        ) from exc

    expires_at = credentials.expiry.isoformat() if credentials.expiry else None

    google_user_id = user_info.get("id")
    if not google_user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google profile response did not include a user ID.",
        )

    email = user_info.get("email")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google profile response did not include an email address.",
        )

    user = db.query(User).filter(User.email == email).one_or_none()
    if user is None:
        user = User(
            email=email,
            display_name=user_info.get("name"),
            picture_url=user_info.get("picture"),
            locale=user_info.get("locale"),
        )
        db.add(user)
        db.flush()
    else:
        user.display_name = user_info.get("name") or user.display_name
        user.picture_url = user_info.get("picture") or user.picture_url
        user.locale = user_info.get("locale") or user.locale

    gmail_account = (
        db.query(GmailAccount)
        .filter(GmailAccount.google_user_id == google_user_id)
        .one_or_none()
    )
    refresh_token = credentials.refresh_token
    if gmail_account is None and not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google did not provide a refresh token. Ensure 'access_type=offline' is configured.",
        )

    if gmail_account is None:
        gmail_account = GmailAccount(
            user_id=user.id,
            google_user_id=google_user_id,
            email=email,
            refresh_token_encrypted=encrypt_value(
                refresh_token or "",
                settings.encryption_key,
            ),
            access_token_encrypted=encrypt_value(
                credentials.token or "",
                settings.encryption_key,
            )
            if credentials.token
            else None,
            token_expiry=credentials.expiry,
            scope=" ".join(credentials.scopes or []),
        )
        db.add(gmail_account)
    else:
        gmail_account.user_id = user.id
        gmail_account.email = email
        if refresh_token:
            gmail_account.refresh_token_encrypted = encrypt_value(
                refresh_token,
                settings.encryption_key,
            )
        if credentials.token:
            gmail_account.access_token_encrypted = encrypt_value(
                credentials.token,
                settings.encryption_key,
            )
        gmail_account.token_expiry = credentials.expiry
        gmail_account.scope = " ".join(credentials.scopes or [])
        gmail_account.updated_at = datetime.now(timezone.utc)

    db.commit()

    session_token = create_session_token(
        payload={"sub": str(user.id)},
        secret=settings.encryption_key,
    )
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        max_age=SESSION_COOKIE_MAX_AGE_SECONDS,
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
        path="/",
    )

    return {
        "status": "authenticated",
        "message": "Account connected successfully.",
        "user": serialize_user(user),
        "tokens": {"expiresAt": expires_at},
    }


class AuthenticatedUser(BaseModel):
    id: UUID
    email: str
    display_name: str | None = Field(None, serialization_alias="displayName")
    picture_url: str | None = Field(None, serialization_alias="pictureUrl")
    locale: str | None

    model_config = ConfigDict(populate_by_name=True)


def serialize_user(user: User) -> dict[str, Any]:
    return AuthenticatedUser(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        picture_url=user.picture_url,
        locale=user.locale,
    ).model_dump(by_alias=True)


@router.get("/me")
def get_current_user_route(current_user: User = Depends(require_authenticated_user)) -> dict[str, Any]:
    return {"user": serialize_user(current_user)}


@router.post("/logout")
def logout(
    response: Response,
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.environment == "production",
    )
    return {"status": "logged_out"}
