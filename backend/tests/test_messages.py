from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.deps import auth as auth_deps
from app.api.routes import messages as messages_routes
from app.core.config import Settings, get_settings
from app.core.db import Base, SessionLocal, engine
from app.core.security import encrypt_value
from app.main import app
from app.models import GmailAccount, User


def override_settings() -> Settings:
    base = Settings()
    return base.model_copy(
        update={
            "environment": "test",
            "encryption_key": "super-secret-key",
            "google_client_id": "test-client-id",
            "google_client_secret": "test-client-secret",
            "google_redirect_uri": "http://localhost:5173/oauth/callback",
        }
    )


@pytest.fixture(autouse=True)
def _override_dependencies():
    app.dependency_overrides[get_settings] = override_settings
    yield
    app.dependency_overrides.pop(get_settings, None)


@pytest.fixture(autouse=True)
def _database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def user(db_session):
    instance = User(email="tester@example.com")
    db_session.add(instance)
    db_session.commit()
    db_session.refresh(instance)
    return instance


class DummyGmailService:
    def __init__(self, messages: list[dict[str, Any]]):
        self.messages = messages
        self.called_with: GmailAccount | None = None

    def fetch_recent_messages(self, account: GmailAccount):
        self.called_with = account
        return self.messages


@pytest.fixture()
def gmail_account(db_session, user):
    settings = override_settings()
    account = GmailAccount(
        user_id=user.id,
        google_user_id="google-user-123",
        email=user.email,
        refresh_token_encrypted=encrypt_value("refresh-token", settings.encryption_key),
        access_token_encrypted=encrypt_value("access-token", settings.encryption_key),
        token_expiry=datetime.now(timezone.utc),
        scope=" ".join(settings.google_scopes),
    )
    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)
    return account


@pytest.fixture()
def client(user, gmail_account):
    app.dependency_overrides[auth_deps.require_authenticated_user] = lambda: user
    yield TestClient(app)
    app.dependency_overrides.pop(auth_deps.require_authenticated_user, None)


def test_messages_snapshot_returns_gmail_messages(client: TestClient, gmail_account: GmailAccount):
    sample_messages = [
        {
            "id": "1",
            "threadId": "t1",
            "from": "example@example.com",
            "subject": "Hello",
            "snippet": "Snippet",
            "receivedAt": datetime.now(timezone.utc).isoformat(),
            "category": "inbox",
            "replyable": False,
        }
    ]
    dummy_service = DummyGmailService(sample_messages)

    app.dependency_overrides[messages_routes.get_gmail_service] = lambda: dummy_service

    response = client.get("/api/messages/snapshot")
    assert response.status_code == 200
    data = response.json()
    assert data["messages"] == sample_messages
    assert dummy_service.called_with is not None
    assert dummy_service.called_with.id == gmail_account.id

    app.dependency_overrides.pop(messages_routes.get_gmail_service, None)


def test_messages_snapshot_returns_empty_when_no_account(client: TestClient, db_session, user):
    # Remove Gmail accounts
    db_session.query(GmailAccount).delete()
    db_session.commit()

    app.dependency_overrides[messages_routes.get_gmail_service] = lambda: DummyGmailService([])

    response = client.get("/api/messages/snapshot")
    assert response.status_code == 200
    data = response.json()
    assert data["messages"] == []

    app.dependency_overrides.pop(messages_routes.get_gmail_service, None)
