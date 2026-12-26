"""Contact form endpoint: sends real mail settings to SMTP and never fakes success."""

from __future__ import annotations

import smtplib

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from scope.api import contact

FORM = {"name": "Test User", "email": "visitor@example.com", "topic": "Product demo", "message": "Hello\nteam"}


class FakeSMTP:
    sent: list = []
    calls: list = []
    fail = False

    def __init__(self, host, port, **_):
        FakeSMTP.calls.append((host, port))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def starttls(self, **_):
        FakeSMTP.calls.append("starttls")

    def login(self, user, password):
        FakeSMTP.calls.append("login")
        if FakeSMTP.fail:
            raise smtplib.SMTPAuthenticationError(535, b"bad credentials")

    def send_message(self, mail):
        FakeSMTP.sent.append(mail)


@pytest.fixture
def client(monkeypatch):
    FakeSMTP.sent, FakeSMTP.calls, FakeSMTP.fail = [], [], False
    contact._recent.clear()
    monkeypatch.setattr(contact.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(contact.smtplib, "SMTP_SSL", FakeSMTP)
    monkeypatch.setenv("SCOPE_SMTP_USER", "team@example.com")
    monkeypatch.setenv("SCOPE_SMTP_PASSWORD", "test-only")
    monkeypatch.setenv("SCOPE_CONTACT_TO", "inbox@example.com")
    monkeypatch.delenv("SCOPE_SMTP_HOST", raising=False)
    monkeypatch.delenv("SCOPE_SMTP_PORT", raising=False)
    app = FastAPI()
    app.include_router(contact.router)
    return TestClient(app)


def test_message_is_emailed_over_tls_with_reply_to(client) -> None:
    assert client.post("/api/v1/contact", json=FORM).json() == {"status": "sent"}
    assert FakeSMTP.calls == [("smtp.gmail.com", 587), "starttls", "login"]
    mail = FakeSMTP.sent[0]
    assert (mail["To"], mail["Reply-To"]) == ("inbox@example.com", "visitor@example.com")
    assert "Hello\nteam" in mail.get_content()


def test_missing_settings_are_reported_not_hidden(client, monkeypatch) -> None:
    monkeypatch.setenv("SCOPE_SMTP_PASSWORD", "")
    assert client.post("/api/v1/contact", json=FORM).status_code == 503
    assert not FakeSMTP.sent


def test_mail_failure_returns_error(client) -> None:
    FakeSMTP.fail = True
    r = client.post("/api/v1/contact", json=FORM)
    assert r.status_code == 502
    assert "credentials" not in r.text


@pytest.mark.parametrize(
    "bad",
    [{"email": "not-an-email"}, {"email": "a@b.com\nBcc: x@y.com"}, {"email": "a@b.com,c@d.com"}, {"message": "  "}, {"message": "x" * 5001}],
)
def test_invalid_input_is_rejected(client, bad) -> None:
    assert client.post("/api/v1/contact", json={**FORM, **bad}).status_code == 422
    assert not FakeSMTP.sent


def test_line_breaks_cannot_add_headers(client) -> None:
    client.post("/api/v1/contact", json={**FORM, "name": "A\r\nBcc: x@example.com"})
    assert FakeSMTP.sent[0]["Bcc"] is None


def test_repeated_messages_are_limited(client) -> None:
    codes = [client.post("/api/v1/contact", json=FORM).status_code for _ in range(contact.RATE_LIMIT + 1)]
    assert codes == [200] * contact.RATE_LIMIT + [429]


def test_main_app_serves_contact_route() -> None:
    from scope.api.app import app

    assert "/api/v1/contact" in app.openapi()["paths"]
