"""Authentication request and response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class AuthCustomer(BaseModel):
    """Authenticated user/customer DTO matching frontend AuthCustomer."""

    id: str
    name: str
    email: str | None = None
    phone: str
    role: Literal["customer", "admin"] = "customer"
    created_at: datetime


class RegisterRequest(BaseModel):
    """Customer registration payload."""

    name: str = Field(min_length=1, max_length=120)
    email: str | None = Field(default=None, max_length=255)
    phone: str = Field(min_length=6, max_length=20)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    """Customer/admin login payload supporting phone or email identifier."""

    identifier: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=128)
