"""Profile and account deletion schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UpdateProfileRequest(BaseModel):
    """Partial update payload for the authenticated user's profile."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, min_length=6, max_length=20)


class DeletionRequestResponse(BaseModel):
    """Response returned when submitting or viewing an account deletion request."""

    request_id: str
    status: str
    submitted_at: datetime
    resolved_at: datetime | None = None
