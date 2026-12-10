"""Pydantic schemas for PIN code serviceability check and admin management."""

from __future__ import annotations

import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

_PINCODE_RE = re.compile(r"^[0-9]{6}$")


def normalize_pincode(value: str) -> str:
    """Trim and validate a 6-digit Indian PIN code."""
    cleaned = value.strip()
    if not _PINCODE_RE.fullmatch(cleaned):
        raise ValueError("PIN code must be a 6-digit numeric string.")
    return cleaned


def _normalize_required_text(value: str, *, field_label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_label} must not be empty.")
    return cleaned


class ServiceabilityCheckRequest(BaseModel):
    """Public request payload for checking PIN code serviceability."""

    pincode: str = Field(min_length=6, max_length=16)

    @field_validator("pincode")
    @classmethod
    def _validate_pincode(cls, value: str) -> str:
        return normalize_pincode(value)


class ServiceabilitySlot(BaseModel):
    """Optional delivery slot metadata returned alongside serviceability."""

    id: str
    label: str
    start_utc: str | None = None
    end_utc: str | None = None


class ServiceabilityCheckResponse(BaseModel):
    """Public response indicating whether a PIN code is currently serviceable."""

    pincode: str
    serviceable: bool
    city: str | None = None
    state: str | None = None
    min_order_minor: int | None = None
    delivery_fee_minor: int | None = None
    notes: str | None = None
    available_slots: list[ServiceabilitySlot] = Field(default_factory=list)


class AdminServiceablePincodeCreate(BaseModel):
    """Admin payload to configure a new serviceable PIN code."""

    pincode: str = Field(min_length=6, max_length=16)
    city: str = Field(min_length=1, max_length=120)
    state: str = Field(min_length=1, max_length=120)
    is_active: bool = True
    min_order_minor: int = Field(default=0, ge=0)
    delivery_fee_minor: int = Field(default=0, ge=0)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("pincode")
    @classmethod
    def _validate_pincode(cls, value: str) -> str:
        return normalize_pincode(value)

    @field_validator("city")
    @classmethod
    def _validate_city(cls, value: str) -> str:
        return _normalize_required_text(value, field_label="City")

    @field_validator("state")
    @classmethod
    def _validate_state(cls, value: str) -> str:
        return _normalize_required_text(value, field_label="State")

    @field_validator("notes")
    @classmethod
    def _validate_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class AdminServiceablePincodeUpdate(BaseModel):
    """Admin payload to update or toggle an existing serviceable PIN code."""

    city: str | None = Field(default=None, min_length=1, max_length=120)
    state: str | None = Field(default=None, min_length=1, max_length=120)
    is_active: bool | None = None
    min_order_minor: int | None = Field(default=None, ge=0)
    delivery_fee_minor: int | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("city")
    @classmethod
    def _validate_city(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_required_text(value, field_label="City")

    @field_validator("state")
    @classmethod
    def _validate_state(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_required_text(value, field_label="State")

    @field_validator("notes")
    @classmethod
    def _validate_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class AdminServiceablePincodeResponse(BaseModel):
    """Admin representation of a configured serviceable PIN code."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    pincode: str
    city: str
    state: str
    is_active: bool
    min_order_minor: int
    delivery_fee_minor: int
    notes: str | None
    created_at: datetime
    updated_at: datetime
