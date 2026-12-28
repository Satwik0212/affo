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
_UUID_RE = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
)
_ISO_DATETIME_SPAN_RE = re.compile(
    r"\b\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?\b"
)
_PHONE_RE = re.compile(r"(?<![A-Za-z0-9])(\+?\d[\d\s\-().]{8,}\d)(?![A-Za-z0-9])")


def _redact_phone_numbers(text: str) -> str:
    excluded_spans = [
        *[m.span() for m in _UUID_RE.finditer(text)],
        *[m.span() for m in _ISO_DATETIME_SPAN_RE.finditer(text)],
    ]

    def _replace(match: re.Match[str]) -> str:
        start, end = match.span(1)
        if any(not (end <= ex_start or start >= ex_end) for ex_start, ex_end in excluded_spans):
            return match.group(1)
        candidate = match.group(1)
        digit_count = sum(ch.isdigit() for ch in candidate)
        if digit_count < 10 or digit_count > 15:
            return candidate
        return "[REDACTED_PHONE]"

    return _PHONE_RE.sub(_replace, text)


def redact_sensitive_text(text: str) -> str:
    """Redact secrets, tokens, credentials, emails, and phone numbers from log text."""
    redacted = _DB_URL_RE.sub(r"\1[REDACTED]\3", text)
    redacted = _BEARER_RE.sub(r"\1[REDACTED]", redacted)
    redacted = _SECRET_KV_RE.sub(r"\1\2[REDACTED]", redacted)
    redacted = _EMAIL_RE.sub(r"\1***@\2", redacted)
    redacted = _redact_phone_numbers(redacted)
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
