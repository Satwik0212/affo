"""Regression tests for PII/phone redaction vs UUIDs and order identifiers."""

from __future__ import annotations

from app.core.logging import redact_sensitive_text
from app.services.audit import sanitize_audit_payload


def test_real_indian_phone_numbers_are_redacted() -> None:
    samples = [
        "Customer phone=+919876543210 called",
        "Contact 9876543210 for delivery",
        "Alt +91 98765 43210 and 09876543210",
        "Formatted +91-98765-43210",
    ]
    for sample in samples:
        redacted = redact_sensitive_text(sample)
        assert "9876543210" not in redacted
        assert "98765" not in redacted
        assert "[REDACTED_PHONE]" in redacted


def test_uuids_and_order_ids_are_not_redacted_as_phones() -> None:
    uuid_with_digits = "0b3f7e95-5671-4123-9876-f14b01e1f419"
    order_id = "ANN-2026-F230587887C"
    long_order_id = "ORD-20261227-0DABF6208F6D"
    msg = (
        f"entity_id={uuid_with_digits} order_number={order_id} "
        f"other={long_order_id} created_at=2026-12-27 16:14:40"
    )
    redacted = redact_sensitive_text(msg)
    assert uuid_with_digits in redacted
    assert order_id in redacted
    assert long_order_id in redacted
    assert "2026-12-27 16:14:40" in redacted
    assert "[REDACTED_PHONE]" not in redacted


def test_audit_payload_still_redacts_phone_fields_and_embedded_phones() -> None:
    payload = sanitize_audit_payload(
        {
            "order_id": "0b3f7e95-5671-4123-9876-f14b01e1f419",
            "order_number": "ANN-2026-F230587887C",
            "phone": "+919876543210",
            "note": "Call +919876543210 at gate",
        }
    )
    assert payload["order_id"] == "0b3f7e95-5671-4123-9876-f14b01e1f419"
    assert payload["order_number"] == "ANN-2026-F230587887C"
    assert payload["phone"] == "[REDACTED]"
    assert "[REDACTED_PHONE]" in payload["note"]
