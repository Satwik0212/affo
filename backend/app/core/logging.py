"""Structured application logging with request_id correlation and PII/secret redaction."""

import logging
import re

from app.core.request_context import get_request_id

_SECRET_KV_RE = re.compile(
    r"(?i)\b(password|passwd|secret|token|api_key|apikey|authorization|cookie|affo_session)"
    r"(\s*[=:]\s*)([^\s,;\"']+)"
)
_BEARER_RE = re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9\-._~+/]+=*")
_DB_URL_RE = re.compile(r"(?i)(postgresql(?:\+\w+)?://[^:\s]+:)([^@\s]+)(@)")
_EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
_PHONE_RE = re.compile(r"(?<!\d)(\+?\d[\d\s\-().]{7,}\d)(?!\d)")


def redact_sensitive_text(text: str) -> str:
    """Redact secrets, tokens, credentials, emails, and phone numbers from log text."""
    redacted = _DB_URL_RE.sub(r"\1[REDACTED]\3", text)
    redacted = _BEARER_RE.sub(r"\1[REDACTED]", redacted)
    redacted = _SECRET_KV_RE.sub(r"\1\2[REDACTED]", redacted)
    redacted = _EMAIL_RE.sub(r"\1***@\2", redacted)
    redacted = _PHONE_RE.sub("[REDACTED_PHONE]", redacted)
    return redacted


class RequestIdFilter(logging.Filter):
    """Inject the current request_id into every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = get_request_id() or "-"
        return True


class PIIRedactionFilter(logging.Filter):
    """Redact PII and secrets from log messages before formatting."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        record.msg = redact_sensitive_text(message)
        record.args = ()
        return True


def configure_logging(level: str = "INFO") -> None:
    """Configure root logging with request_id correlation and PII/secret redaction."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    handler = logging.StreamHandler()
    handler.addFilter(RequestIdFilter())
    handler.addFilter(PIIRedactionFilter())
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s %(levelname)s [request_id=%(request_id)s] %(name)s: %(message)s"
        )
    )

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(numeric_level)
    root_logger.addHandler(handler)
