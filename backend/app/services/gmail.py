from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, List

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import decrypt_value, encrypt_value
from app.models import GmailAccount


class GmailServiceError(Exception):
    """Raised when Gmail operations fail."""


class GmailService:
    PROMOTION_LABELS = {"CATEGORY_PROMOTIONS", "CATEGORY_FORUMS"}
    UPDATE_LABELS = {"CATEGORY_UPDATES"}
    PERSONAL_LABELS = {"CATEGORY_PERSONAL"}
    IMPORTANT_LABELS = {"IMPORTANT"}
    NO_REPLY_PATTERNS = (
        "noreply",
        "no-reply",
        "do-not-reply",
        "donotreply",
        "auto",
    )
    NEEDS_REPLY_KEYWORDS = (
        "can you",
        "could you",
        "please respond",
        "please reply",
        "action required",
        "urgent",
        "asap",
        "let me know",
        "follow up",
        "looking forward to your response",
    )
    FOLLOW_UP_KEYWORDS = (
        "reminder",
        "follow up",
        "checking in",
        "touching base",
    )
    PROFESSIONAL_KEYWORDS = {
        "finance": (
            "invoice",
            "payment",
            "billing",
            "receipt",
            "purchase order",
            "expense report",
        ),
        "legal": (
            "contract",
            "agreement",
            "compliance",
            "legal",
            "nda",
            "terms",
        ),
        "hr": (
            "payroll",
            "benefits",
            "hiring",
            "recruiting",
            "interview",
            "policy",
        ),
        "sales": (
            "proposal",
            "quote",
            "pricing",
            "renewal",
            "deal",
            "pipeline",
            "opportunity",
        ),
        "support": (
            "ticket",
            "incident",
            "bug",
            "outage",
            "downtime",
            "support",
        ),
    }
    CATEGORY_REPLY_DEFAULTS = {
        "newsletter": False,
        "other": False,
        "finance": False,
        "support": True,
        "sales": True,
        "legal": True,
        "hr": True,
        "important": True,
        "needs_reply": True,
        "follow_up": True,
    }

    def __init__(self, settings: Settings, db: Session) -> None:
        self._settings = settings
        self._db = db

    def _build_credentials(self, account: GmailAccount) -> Credentials:
        refresh_token = decrypt_value(
            account.refresh_token_encrypted, self._settings.encryption_key
        )
        access_token = (
            decrypt_value(account.access_token_encrypted, self._settings.encryption_key)
            if account.access_token_encrypted
            else None
        )

        scopes = account.scope.split() if account.scope else self._settings.google_scopes
        credentials = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=self._settings.google_client_id,
            client_secret=self._settings.google_client_secret,
            scopes=scopes,
        )

        needs_refresh = credentials.expired or not credentials.token
        if needs_refresh and credentials.refresh_token:
            try:
                credentials.refresh(GoogleRequest())
            except RefreshError as exc:  # pragma: no cover - depends on Google response
                raise GmailServiceError(f"Failed to refresh Gmail credentials: {exc}") from exc

            account.access_token_encrypted = encrypt_value(
                credentials.token, self._settings.encryption_key
            )
            account.token_expiry = credentials.expiry
            account.scope = " ".join(credentials.scopes or [])
            account.updated_at = datetime.now(timezone.utc)
            self._db.add(account)
            self._db.commit()
        elif needs_refresh and not credentials.refresh_token:
            raise GmailServiceError("Missing refresh token for Gmail account.")

        return credentials

    def fetch_recent_messages(
        self, account: GmailAccount, max_results: int = 10
    ) -> List[dict[str, Any]]:
        try:
            credentials = self._build_credentials(account)
            service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
            response = (
                service.users()
                .messages()
                .list(userId="me", maxResults=max_results, labelIds=["INBOX"])
                .execute()
            )
        except HttpError as exc:  # pragma: no cover - network errors
            raise GmailServiceError(f"Gmail API error: {exc}") from exc

        message_ids = response.get("messages", [])
        messages: list[dict[str, Any]] = []

        for item in message_ids:
            try:
                msg = (
                    service.users()
                    .messages()
                    .get(
                        userId="me",
                        id=item["id"],
                        format="metadata",
                        metadataHeaders=["Subject", "From", "Date"],
                    )
                    .execute()
                )
            except HttpError as exc:  # pragma: no cover - network errors
                raise GmailServiceError(f"Gmail API error: {exc}") from exc

            headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
            subject = headers.get("subject", "(No subject)")
            sender = headers.get("from", "Unknown sender")
            date_header = headers.get("date")

            received_at = None
            if date_header:
                try:
                    received_at = parsedate_to_datetime(date_header).astimezone(timezone.utc).isoformat()
                except (TypeError, ValueError):
                    received_at = datetime.now(timezone.utc).isoformat()
            else:
                received_at = datetime.now(timezone.utc).isoformat()

            label_ids = msg.get("labelIds", [])
            category, replyable = self._derive_category(
                label_ids=label_ids,
                sender=sender,
                subject=subject,
                snippet=msg.get("snippet", ""),
            )

            messages.append(
                {
                    "id": msg.get("id"),
                    "threadId": msg.get("threadId"),
                    "from": sender,
                    "subject": subject,
                    "snippet": msg.get("snippet", ""),
                    "receivedAt": received_at,
                    "category": category,
                    "replyable": replyable,
                }
            )

        return messages

    @classmethod
    def _derive_category(
        cls,
        label_ids: list[str],
        sender: str,
        subject: str,
        snippet: str,
    ) -> tuple[str, bool]:
        label_set = set(label_ids or [])
        subject_lower = subject.lower()
        snippet_lower = snippet.lower()
        sender_lower = sender.lower()

        category = "inbox"
        replyable = True

        if label_set & cls.PROMOTION_LABELS:
            return "newsletter", False

        if label_set & cls.UPDATE_LABELS:
            return "other", False

        if label_set & (cls.IMPORTANT_LABELS | cls.PERSONAL_LABELS):
            category = "important"

        professional_category = cls._match_professional_category(
            subject_lower, snippet_lower, sender_lower
        )
        if professional_category:
            category = professional_category

        # Determine replyability based on sender patterns.
        if any(pattern in sender_lower for pattern in cls.NO_REPLY_PATTERNS):
            replyable = False

        # Needs reply / follow-up heuristics only if not already classified strongly.
        needs_reply = cls._contains_keywords(subject_lower, cls.NEEDS_REPLY_KEYWORDS) or (
            "?" in subject and len(subject) < 140
        )
        follow_up = cls._contains_keywords(subject_lower, cls.FOLLOW_UP_KEYWORDS) or cls._contains_keywords(
            snippet_lower, cls.FOLLOW_UP_KEYWORDS
        )

        if category == "inbox":
            if needs_reply:
                category = "needs_reply"
            elif follow_up:
                category = "follow_up"
            elif not replyable:
                category = "other"

        replyable = cls.CATEGORY_REPLY_DEFAULTS.get(category, replyable)

        return category, replyable

    @staticmethod
    def _contains_keywords(text: str, keywords: tuple[str, ...]) -> bool:
        return any(keyword in text for keyword in keywords)

    @classmethod
    def _match_professional_category(cls, subject: str, snippet: str, sender: str) -> str | None:
        for category_name, keywords in cls.PROFESSIONAL_KEYWORDS.items():
            if cls._contains_keywords(subject, keywords) or cls._contains_keywords(
                snippet, keywords
            ):
                return category_name

        if "hr@" in sender or "careers" in sender:
            return "hr"
        if "billing" in sender or "accounting" in sender:
            return "finance"
        if any(token in sender for token in ("support", "helpdesk", "service-desk")):
            return "support"

        return None
