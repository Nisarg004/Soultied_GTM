"""Delivery. Everything is mocked unless the address is on TEST_INBOX_ALLOWLIST and SMTP is set up."""
from __future__ import annotations

import os
import smtplib
import sqlite3
import ssl
from email.message import EmailMessage
from pathlib import Path

from gtm.config import settings
from gtm.factory import Message


def allowlist() -> set[str]:
    return {a.strip().lower() for a in os.environ.get("TEST_INBOX_ALLOWLIST", "").split(",") if a.strip()}


def _send_email(address: str, message: Message, card_path: str | None) -> None:
    if address.lower() not in allowlist():   # checked again at the last step, whoever calls this
        raise PermissionError("address is not on the allowlist")
    email = EmailMessage()
    email["Subject"], email["To"], email["From"] = message.subject, address, os.environ["SMTP_FROM"]
    email.set_content(message.body)
    if card_path and Path(card_path).exists():
        email.add_attachment(Path(card_path).read_bytes(), maintype="image", subtype="png", filename="our-room.png")
    port = int(os.environ.get("SMTP_PORT") or 587)
    with smtplib.SMTP(os.environ["SMTP_HOST"], port, timeout=settings()["llm"]["timeout_seconds"]) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        if os.environ.get("SMTP_USER"):
            smtp.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
        smtp.send_message(email)


def deliver(conn: sqlite3.Connection, user_id: str, channel: str, message: Message, card_path: str | None) -> str:
    """Deliver one message and return how: card, email or mock."""
    if channel == "in_app":
        return "card"
    profile = conn.execute("SELECT email FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    address = (profile["email"] if profile else None) or ""
    if channel == "email" and address.lower() in allowlist() and os.environ.get("SMTP_HOST") and os.environ.get("SMTP_FROM"):
        _send_email(address, message, card_path)
        return "email"
    return "mock"
