from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

SESSION_COOKIE_NAME = "emailcat_session"
SESSION_COOKIE_MAX_AGE_SECONDS = 60 * 60 * 24 * 7  # 7 days


def _derive_fernet_key(raw_key: str) -> bytes:
    if len(raw_key) == 44 and raw_key.endswith("="):
        # Likely a base64 Fernet key already.
        return raw_key.encode("utf-8")
    digest = hashlib.sha256(raw_key.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def get_fernet(raw_key: str) -> Fernet:
    return Fernet(_derive_fernet_key(raw_key))


def encrypt_value(value: str, raw_key: str) -> str:
    fernet = get_fernet(raw_key)
    return fernet.encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_value(token: str, raw_key: str) -> str:
    fernet = get_fernet(raw_key)
    try:
        return fernet.decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:  # pragma: no cover - sanity guard
        raise ValueError("Failed to decrypt token") from exc


def _base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def _base64url_decode(data: str) -> bytes:
    padding = "=" * ((4 - len(data) % 4) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_session_token(
    payload: dict[str, Any],
    secret: str,
    expires_in: int = SESSION_COOKIE_MAX_AGE_SECONDS,
) -> str:
    issued_at = datetime.now(timezone.utc)
    expires_at = issued_at + timedelta(seconds=expires_in)
    body = {
        **payload,
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    serialized = json.dumps(body, separators=(",", ":"), sort_keys=True)
    signature = hmac.new(
        secret.encode("utf-8"),
        serialized.encode("utf-8"),
        hashlib.sha256,
    ).digest()

    return f"{_base64url_encode(serialized.encode('utf-8'))}.{_base64url_encode(signature)}"


def verify_session_token(token: str, secret: str) -> dict[str, Any]:
    try:
        payload_b64, signature_b64 = token.split(".", 1)
    except ValueError as exc:
        raise ValueError("Invalid session token format") from exc

    serialized_bytes = _base64url_decode(payload_b64)
    expected_signature = hmac.new(
        secret.encode("utf-8"),
        serialized_bytes,
        hashlib.sha256,
    ).digest()

    actual_signature = _base64url_decode(signature_b64)
    if not hmac.compare_digest(expected_signature, actual_signature):
        raise ValueError("Session token signature mismatch")

    body = json.loads(serialized_bytes.decode("utf-8"))
    exp = body.get("exp")
    if exp is not None:
        expires_at = datetime.fromtimestamp(exp, tz=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise ValueError("Session token expired")

    return body


def generate_state_pair(secret: str) -> tuple[str, str]:
    state = secrets.token_urlsafe(24)
    signature = _base64url_encode(
        hmac.new(secret.encode("utf-8"), state.encode("utf-8"), hashlib.sha256).digest()
    )
    return state, signature


def verify_state_pair(state: str, signature: str, secret: str) -> bool:
    expected_signature = _base64url_encode(
        hmac.new(secret.encode("utf-8"), state.encode("utf-8"), hashlib.sha256).digest()
    )
    return hmac.compare_digest(expected_signature, signature)
