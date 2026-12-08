"""Saved address CRUD schemas matching frontend AddressDto."""

from pydantic import BaseModel, Field, field_validator


class AddressDto(BaseModel):
    """Saved delivery address DTO."""

    id: str
    recipient_name: str
    phone: str
    line1: str
    locality: str
    city: str
    pincode: str
    delivery_note: str | None = None
    is_default: bool


class CreateAddressPayload(BaseModel):
    """Create saved address request body."""

    recipient_name: str = Field(min_length=1, max_length=120)
    phone: str = Field(min_length=6, max_length=20)
    line1: str = Field(min_length=1, max_length=255)
    locality: str = Field(min_length=1, max_length=120)
    city: str = Field(min_length=1, max_length=120)
    pincode: str = Field(pattern=r"^[0-9]{6}$")
    delivery_note: str | None = Field(default=None, max_length=500)
    is_default: bool = False

    @field_validator("recipient_name", "phone", "line1", "locality", "city")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field cannot be blank.")
        return stripped


class UpdateAddressPayload(BaseModel):
    """Partial update saved address request body."""

    recipient_name: str | None = Field(default=None, min_length=1, max_length=120)
    phone: str | None = Field(default=None, min_length=6, max_length=20)
    line1: str | None = Field(default=None, min_length=1, max_length=255)
    locality: str | None = Field(default=None, min_length=1, max_length=120)
    city: str | None = Field(default=None, min_length=1, max_length=120)
    pincode: str | None = Field(default=None, pattern=r"^[0-9]{6}$")
    delivery_note: str | None = Field(default=None, max_length=500)
    is_default: bool | None = None

    @field_validator("recipient_name", "phone", "line1", "locality", "city")
    @classmethod
    def _reject_blank_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field cannot be blank.")
        return stripped
