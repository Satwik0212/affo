"""Unit tests for F24 audit sanitization, request correlation, and notification rules."""

from __future__ import annotations

import uuid

import pytest

from app.core.errors import ValidationDomainError
from app.core.request_context import reset_request_id, set_request_id
from app.services import audit as audit_service
from app.services import notifications as notifications_service


def test_sanitize_audit_payload_scrubs_secrets_and_pii() -> None:
    raw = {
        "password": "my-secret-password",
        "session_token": "abc-123",
        "nested": {
            "api_key": "sk_live_999",
            "customer_email": "asha@example.com",
            "note": "Contact +919876543210 or Bearer secretToken123",
        },
        "items": [{"reason": "Restock", "cookie": "affo_session=xyz"}],
        "safe_count": 4,
    }
    clean = audit_service.sanitize_audit_payload(raw)
    assert clean["password"] == "[REDACTED]"
    assert clean["session_token"] == "[REDACTED]"
    assert clean["nested"]["api_key"] == "[REDACTED]"
    assert clean["nested"]["customer_email"] == "[REDACTED]"
    assert "[REDACTED_PHONE]" in clean["nested"]["note"]
    assert "secretToken123" not in clean["nested"]["note"]
    assert clean["items"][0]["cookie"] == "[REDACTED]"
    assert clean["items"][0]["reason"] == "Restock"
    assert clean["safe_count"] == 4


def test_record_audit_event_safe_does_not_propagate_errors(monkeypatch) -> None:
    class _FakeNested:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    class _FakeSession:
        def begin_nested(self):
            return _FakeNested()

    def _boom(*_, **__):
        raise ValidationDomainError("bad audit")

    monkeypatch.setattr(audit_service, "record_audit_event", _boom)
    res = audit_service.record_audit_event_safe(
        _FakeSession(),  # type: ignore[arg-type]
        actor_user_id=uuid.uuid4(),
        action="test.action",
        entity_type="test",
    )
    assert res is None


def test_request_id_context_captured_in_audit_payload(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def _fake_create(session, *, actor_user_id, action, entity_type, entity_id, payload):
        captured["payload"] = payload
        return object()

    monkeypatch.setattr(audit_service.audit_repo, "create_audit_event", _fake_create)
    token = set_request_id("req-f24-corr-123")
    try:
        audit_service.record_audit_event(
            object(),  # type: ignore[arg-type]
            actor_user_id=uuid.uuid4(),
            action="order.updated",
            entity_type="order",
            entity_id="ord-1",
            payload={"status": "packed"},
        )
    finally:
        reset_request_id(token)

    assert captured["payload"] == {"status": "packed", "request_id": "req-f24-corr-123"}


def test_notification_rejects_blank_title_or_body() -> None:
    with pytest.raises(ValidationDomainError, match="title"):
        notifications_service.create_admin_notification(
            object(),  # type: ignore[arg-type]
            target_user_id=uuid.uuid4(),
            channel="in_app",
            title="   ",
            body="Valid body",
            actor_user_id=uuid.uuid4(),
        )

    with pytest.raises(ValidationDomainError, match="body"):
        notifications_service.create_admin_notification(
            object(),  # type: ignore[arg-type]
            target_user_id=uuid.uuid4(),
            channel="in_app",
            title="Valid title",
            body="   ",
            actor_user_id=uuid.uuid4(),
        )
