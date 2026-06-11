from __future__ import annotations

from app.services.gmail import GmailService


def test_derive_category_promotions():
    category, replyable = GmailService._derive_category(
        label_ids=["CATEGORY_PROMOTIONS"],
        sender="marketing@example.com",
        subject="Big sale just for you",
        snippet="Save big this weekend",
    )
    assert category == "newsletter"
    assert replyable is False


def test_derive_category_important_label():
    category, replyable = GmailService._derive_category(
        label_ids=["IMPORTANT"],
        sender="ceo@example.com",
        subject="Board update and highlights",
        snippet="Please review ahead of tomorrow's meeting.",
    )
    assert category == "important"
    assert replyable is True


def test_derive_category_follow_up():
    category, replyable = GmailService._derive_category(
        label_ids=["INBOX"],
        sender="colleague@example.com",
        subject="Friendly reminder about the deck",
        snippet="Just checking in on the slides we discussed.",
    )
    assert category == "follow_up"
    assert replyable is True


def test_derive_category_needs_reply_from_keywords():
    category, replyable = GmailService._derive_category(
        label_ids=["INBOX"],
        sender="client@example.com",
        subject="Action required: project status",
        snippet="Let me know by tomorrow.",
    )
    assert category == "needs_reply"
    assert replyable is True


def test_derive_category_no_reply_sender():
    category, replyable = GmailService._derive_category(
        label_ids=["INBOX"],
        sender="noreply@service.com",
        subject="System notification",
        snippet="This is an automated message.",
    )
    assert category == "other"
    assert replyable is False


def test_derive_category_finance_keywords():
    category, replyable = GmailService._derive_category(
        label_ids=["INBOX"],
        sender="billing@vendor.com",
        subject="Invoice INV-12345 available",
        snippet="Please process the payment by end of day.",
    )
    assert category == "finance"
    assert replyable is False


def test_derive_category_legal_keywords():
    category, replyable = GmailService._derive_category(
        label_ids=["INBOX"],
        sender="legal@partner.com",
        subject="Updated partnership contract",
        snippet="Attached is the revised agreement.",
    )
    assert category == "legal"
    assert replyable is True


def test_derive_category_hr_sender():
    category, replyable = GmailService._derive_category(
        label_ids=["INBOX"],
        sender="hr@company.com",
        subject="Benefits enrollment window",
        snippet="Reminder to select your benefits.",
    )
    assert category == "hr"
    assert replyable is True


def test_derive_category_sales_keywords():
    category, replyable = GmailService._derive_category(
        label_ids=["INBOX"],
        sender="rep@salesforce.com",
        subject="Proposal draft and pricing breakdown",
        snippet="Here is the quote you requested.",
    )
    assert category == "sales"
    assert replyable is True


def test_derive_category_support_keywords():
    category, replyable = GmailService._derive_category(
        label_ids=["INBOX"],
        sender="support@vendor.com",
        subject="Ticket #12345 update",
        snippet="We are investigating the incident and will respond shortly.",
    )
    assert category == "support"
    assert replyable is True
