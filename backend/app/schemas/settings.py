"""Storefront and admin store settings schemas (UPI QR payment configuration)."""

from __future__ import annotations

from datetime import datetime
from urllib.parse import unquote, urlparse

from pydantic import BaseModel, Field, field_validator


def validate_https_media_url(value: str, *, field_name: str = "url") -> str:
    """Validate and normalize an HTTPS media URL without whitespace or traversal segments."""
    clean = value.strip()
    if not clean:
        raise ValueError(f"{field_name} must not be empty.")
    if len(clean) > 500:
        raise ValueError(f"{field_name} must not exceed 500 characters.")
    if any(ch.isspace() for ch in clean):
        raise ValueError(f"{field_name} must not contain whitespace.")
    if "\\" in clean:
        raise ValueError(f"{field_name} must not contain backslashes.")
    if not clean.startswith("https://"):
        raise ValueError(f"{field_name} must start with https://.")
    parsed = urlparse(clean)
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise ValueError(f"{field_name} must be a valid HTTPS URL.")
    if not parsed.path or parsed.path.endswith("/"):
        raise ValueError(f"{field_name} must reference a non-empty file path.")

    decoded_path = parsed.path
    for _ in range(5):
        if "\\" in decoded_path:
            raise ValueError(f"{field_name} must not contain backslashes.")
        segments = [seg for seg in decoded_path.split("/") if seg]
        if any(seg == ".." for seg in segments):
            raise ValueError(f"{field_name} must not contain '..' path segments.")
        next_path = unquote(decoded_path)
        if next_path == decoded_path:
            break
        decoded_path = next_path
    else:
        if "\\" in decoded_path or any(seg == ".." for seg in decoded_path.split("/") if seg):
            raise ValueError(f"{field_name} contains invalid path traversal.")
        if unquote(decoded_path) != decoded_path:
            raise ValueError(f"{field_name} contains excessive percent-encoding.")

    if not [seg for seg in decoded_path.split("/") if seg]:
        raise ValueError(f"{field_name} must reference a non-empty file path.")
    return clean


class PublicPaymentConfigResponse(BaseModel):
    """Public checkout payment configuration DTO."""

    upi_qr_enabled: bool
    upi_qr_image_url: str | None = None
    upi_id: str | None = None
    upi_payee_name: str | None = None
    reservation_hold_minutes: int


class AdminUpiQrConfigResponse(BaseModel):
    """Admin UPI QR configuration DTO."""

    upi_qr_enabled: bool
    upi_qr_image_url: str | None = None
    upi_id: str | None = None
    upi_payee_name: str | None = None
    updated_at: datetime | None = None


class AdminUpiQrUpdateRequest(BaseModel):
    """Admin payload to configure or update static UPI QR payment settings."""

    upi_qr_image_url: str = Field(min_length=1, max_length=500)
    upi_id: str | None = Field(default=None, max_length=120)
    upi_payee_name: str | None = Field(default=None, max_length=120)

    @field_validator("upi_qr_image_url")
    @classmethod
    def validate_qr_url(cls, value: str) -> str:
        return validate_https_media_url(value, field_name="upi_qr_image_url")

    @field_validator("upi_id", "upi_payee_name")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None
