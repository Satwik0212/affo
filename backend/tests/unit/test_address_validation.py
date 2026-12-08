"""Unit tests for F10 address request schema validation."""

import pytest
from pydantic import ValidationError

from app.schemas.address import CreateAddressPayload, UpdateAddressPayload


def test_create_address_rejects_whitespace_and_invalid_pincode() -> None:
    with pytest.raises(ValidationError):
        CreateAddressPayload(
            recipient_name="   ",
            phone="9876543210",
            line1="12 MG Road",
            locality="Camp",
            city="Pune",
            pincode="411001",
        )

    with pytest.raises(ValidationError):
        CreateAddressPayload(
            recipient_name="Asha Rao",
            phone="9876543210",
            line1="12 MG Road",
            locality="Camp",
            city="Pune",
            pincode="41100",
        )


def test_update_address_rejects_whitespace_fields() -> None:
    with pytest.raises(ValidationError):
        UpdateAddressPayload(city="   ")
    with pytest.raises(ValidationError):
        UpdateAddressPayload(line1="\t\n")

    valid = UpdateAddressPayload(city="  Mumbai  ", is_default=True)
    assert valid.city == "Mumbai"
    assert valid.is_default is True
