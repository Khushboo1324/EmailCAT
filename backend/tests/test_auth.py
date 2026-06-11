from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.routes import auth as auth_routes
from app.core.config import Settings, get_settings
from app.core.db import Base, SessionLocal, engine
from app.models import GmailAccount, User
from app.main import app


class DummyCredentials:
    def __init__(self) -> None:
        self.token = "access-token"
        self.refresh_token = "refresh-token"
        self.id_token = "id-token"
        self.expiry = datetime.now(timezone.utc)
        self.scopes = ["scope-1", "scope-2"]
        self.token_response = {"token_type": "Bearer"}


class DummyFlow:
    def __init__(self) -> None:
        self._credentials = DummyCredentials()
        self.code: str | None = None

    @property
    def credentials(self) -> DummyCredentials:
        return self._credentials

    def fetch_token(self, *, code: str) -> None:
        self.code = code


def fake_oauth_service() -> Any:
    class _UserInfo:
        def get(self) -> "_UserInfo":
            return self

        def execute(self) -> dict[str, Any]:
            return {
                "id": "google-user-123",
                "email": "tester@example.com",
                "verified_email": True,
                "name": "Test User",
                "given_name": "Test",
                "family_name": "User",
                "picture": "https://example.com/avatar.png",
                "locale": "en",
            }

    class _Service:
        def userinfo(self) -> _UserInfo:
            return _UserInfo()

    return _Service()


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
def _prepare_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(auth_routes, "_build_flow", lambda settings: DummyFlow())
    monkeypatch.setattr(auth_routes, "build", lambda *args, **kwargs: fake_oauth_service())
    with TestClient(app) as test_client:
        yield test_client


def test_auth_config_returns_state(client: TestClient):
    response = client.get("/api/auth/config")
    assert response.status_code == 200
    data = response.json()
    assert data["configured"] is True
    assert data["state"]
    assert data["stateSignature"]


def test_oauth_callback_creates_user_and_session(client: TestClient):
    config = client.get("/api/auth/config").json()
    payload = {
        "code": "auth-code",
        "state": config["state"],
        "stateSignature": config["stateSignature"],
    }

    response = client.post("/api/auth/callback", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "authenticated"
    assert body["user"]["email"] == "tester@example.com"
    assert "emailcat_session" in response.cookies

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "tester@example.com"

    with SessionLocal() as session:
        assert session.query(User).count() == 1
        account = session.query(GmailAccount).one()
        assert account.email == "tester@example.com"
        assert account.refresh_token_encrypted != ""

    logout_response = client.post("/api/auth/logout")
    assert logout_response.status_code == 200
    assert logout_response.json()["status"] == "logged_out"

    me_after_logout = client.get("/api/auth/me")
    assert me_after_logout.status_code == 401


def test_oauth_callback_rejects_invalid_state(client: TestClient):
    payload = {
        "code": "auth-code",
        "state": "invalid",
        "stateSignature": "invalid",
    }
    response = client.post("/api/auth/callback", json=payload)
    assert response.status_code == 400
