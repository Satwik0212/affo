"""Pydantic schemas for configurable delivery slots and availability."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _normalize_required_text(value: str, *, field_label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_label} must not be empty.")
    return cleaned


def _normalize_optional_notes(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class DeliverySlotPublicResponse(BaseModel):
    """Customer-facing delivery slot representation with remaining capacity."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slot_date: date
    label: str
    start_time: time
    end_time: time
    cutoff_time: time
    remaining_capacity: int
    notes: str | None = None


class AvailableDeliverySlotsResponse(BaseModel):
    """Public response listing currently open delivery slots in Asia/Kolkata."""

    timezone: str = "Asia/Kolkata"
    slots: list[DeliverySlotPublicResponse] = Field(default_factory=list)


class AdminDeliverySlotCreate(BaseModel):
    """Admin payload to configure a new delivery slot."""

    slot_date: date
    label: str = Field(min_length=1, max_length=120)
    start_time: time
    end_time: time
    cutoff_time: time
    capacity: int = Field(ge=0)
    is_active: bool = True
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("label")
    @classmethod
    def _validate_label(cls, value: str) -> str:
        return _normalize_required_text(value, field_label="Label")

    @field_validator("notes")
    @classmethod
    def _validate_notes(cls, value: str | None) -> str | None:
        return _normalize_optional_notes(value)

    @model_validator(mode="after")
    def _validate_time_window(self) -> AdminDeliverySlotCreate:
        if self.start_time >= self.end_time:
            raise ValueError("start_time must be strictly before end_time.")
        if self.cutoff_time > self.end_time:
            raise ValueError("cutoff_time must not be after end_time.")
        return self


class AdminDeliverySlotUpdate(BaseModel):
    """Admin payload to update an existing delivery slot."""

    slot_date: date | None = None
    label: str | None = Field(default=None, min_length=1, max_length=120)
    start_time: time | None = None
    end_time: time | None = None
    cutoff_time: time | None = None
    capacity: int | None = Field(default=None, ge=0)
    is_active: bool | None = None
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("label")
    @classmethod
    def _validate_label(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_required_text(value, field_label="Label")

    @field_validator("notes")
    @classmethod
    def _validate_notes(cls, value: str | None) -> str | None:
        return _normalize_optional_notes(value)


class AdminDeliverySlotResponse(BaseModel):
    """Admin representation of a configured delivery slot."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slot_date: date
    label: str
    start_time: time
    end_time: time
    cutoff_time: time
    capacity: int
    reserved_count: int
    remaining_capacity: int
    is_active: bool
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class AdminDeliveryDispatchMessageResponse(BaseModel):
    """Admin WhatsApp dispatch summary and share URL generated from an order."""

    order_id: uuid.UUID
    order_number: str
    order_status: str
    payment_method: str
    payment_status: str
    currency: str
    total_minor: int
    amount_due_minor: int
    message_text: str
    whatsapp_share_url: str
    generated_at: datetime
