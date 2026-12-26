"""Contact form endpoint: emails website messages to the project team over SMTP."""

from __future__ import annotations

import os
import re
import smtplib
import ssl
import time
from collections import deque
from email.message import EmailMessage
from threading import Lock

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from scope.logging_config import setup_logging

logger = setup_logging()
router = APIRouter()

SMTP_TIMEOUT_SECONDS = 15
RATE_LIMIT = 5
RATE_WINDOW_SECONDS = 600
_EMAIL = re.compile(r"[^@\s<>,;:\"()\[\]\\]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")
_recent: dict[str, deque[float]] = {}
_lock = Lock()


class ContactRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., max_length=254)
    topic: str = Field(..., min_length=1, max_length=100)
    message: str = Field(..., min_length=1, max_length=5000)

    @field_validator("name", "topic")
    @classmethod
    def _single_line(cls, value: str) -> str:
        # These go into the subject header, so line breaks must not survive.
        return " ".join(value.split())

    @field_validator("email")
    @classmethod
    def _valid_email(cls, value: str) -> str:
        if not value.isascii() or not _EMAIL.fullmatch(value):
            raise ValueError("Enter a valid email address.")
        return value


def smtp_config() -> dict[str, str | int] | None:
    """Return mail settings, or None when the account is not configured."""
    user = os.getenv("SCOPE_SMTP_USER", "").strip()
    password = os.getenv("SCOPE_SMTP_PASSWORD", "").strip()
    if not user or not password:
        return None
    return {
        "host": os.getenv("SCOPE_SMTP_HOST", "").strip() or "smtp.gmail.com",
        "port": int(os.getenv("SCOPE_SMTP_PORT", "").strip() or 587),
        "user": user,
        "password": password,
        "to": os.getenv("SCOPE_CONTACT_TO", "").strip() or user,
    }


def _check_rate_limit(client: str) -> None:
    now = time.monotonic()
    with _lock:
        for key in [k for k, sent in _recent.items() if now - sent[-1] > RATE_WINDOW_SECONDS]:
            del _recent[key]
        sent = _recent.setdefault(client, deque())
        while sent and now - sent[0] > RATE_WINDOW_SECONDS:
            sent.popleft()
        if len(sent) >= RATE_LIMIT:
            raise HTTPException(429, "Too many messages. Please try again in a few minutes.")
        sent.append(now)


def _send(config: dict[str, str | int], body: ContactRequest) -> None:
    mail = EmailMessage()
    mail["Subject"] = f"[SCOPE contact] {body.topic} - {body.name}"
    mail["From"] = config["user"]
    mail["To"] = config["to"]
    mail["Reply-To"] = body.email
    mail.set_content(
        f"Name: {body.name}\nEmail: {body.email}\nTopic: {body.topic}\n\n{body.message}\n"
    )
    context = ssl.create_default_context()
    host, port = config["host"], config["port"]
    if port == 465:
        server = smtplib.SMTP_SSL(host, port, timeout=SMTP_TIMEOUT_SECONDS, context=context)
    else:
        server = smtplib.SMTP(host, port, timeout=SMTP_TIMEOUT_SECONDS)
    with server:
        if port != 465:
            server.starttls(context=context)
        server.login(config["user"], config["password"])
        server.send_message(mail)


@router.post("/api/v1/contact")
def contact(body: ContactRequest, request: Request) -> dict[str, str]:
    try:
        config = smtp_config()
    except ValueError:
        logger.error("SCOPE_SMTP_PORT must be a number.")
        config = None
    if config is None:
        raise HTTPException(503, "Email is not set up on this server yet. Your message was not sent.")
    _check_rate_limit(request.client.host if request.client else "unknown")
    try:
        _send(config, body)
    except (smtplib.SMTPException, OSError, ValueError) as exc:
        # Log the error type only: SMTP errors can quote addresses.
        logger.error("Contact email failed: %s", type(exc).__name__)
        raise HTTPException(502, "Your message could not be sent. Please try again later.") from exc
    return {"status": "sent"}
