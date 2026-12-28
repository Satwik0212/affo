"""Admin media endpoints for signed ImageKit direct browser uploads."""

import hashlib
import hmac
import time
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import require_admin
from app.core.config import get_settings
from app.core.errors import DomainError
from app.models.user import User
from app.schemas.admin import AdminImageKitAuthRequest, ImageKitUploadAuthResponse

router = APIRouter(prefix="/admin/media", tags=["admin-media"])

_UPLOAD_AUTH_TTL_SECONDS = 600
_IMAGEKIT_FOLDERS = {
    "product": "/annapurna/products",
    "payment_qr": "/annapurna/payment-qr",
}


@router.post("/imagekit-auth", response_model=ImageKitUploadAuthResponse)
def create_imagekit_upload_auth(
    admin: Annotated[User, Depends(require_admin)],
    payload: AdminImageKitAuthRequest | None = None,
) -> ImageKitUploadAuthResponse:
    """Issue a short-lived HMAC-SHA1 ImageKit upload signature for admins only."""
    del admin
    purpose = payload.purpose if payload is not None else "product"
    folder = _IMAGEKIT_FOLDERS[purpose]
    settings = get_settings()
    public_key = (settings.imagekit_public_key or "").strip()
    private_key = (settings.imagekit_private_key or "").strip()
    url_endpoint = (settings.imagekit_url_endpoint or "").strip().rstrip("/")

    if not public_key or not private_key or not url_endpoint:
        raise DomainError(
            "ImageKit upload is not configured. Set IMAGEKIT_PUBLIC_KEY, "
            "IMAGEKIT_PRIVATE_KEY, and IMAGEKIT_URL_ENDPOINT.",
            code="imagekit_not_configured",
            status_code=503,
        )

    if not url_endpoint.startswith("https://"):
        raise DomainError(
            "IMAGEKIT_URL_ENDPOINT must be an HTTPS URL.",
            code="imagekit_not_configured",
            status_code=503,
        )

    token = str(uuid.uuid4())
    expire = int(time.time()) + _UPLOAD_AUTH_TTL_SECONDS
    signature_payload = f"{token}{expire}".encode()
    signature = hmac.new(
        private_key.encode("utf-8"),
        signature_payload,
        hashlib.sha1,
    ).hexdigest()

    return ImageKitUploadAuthResponse(
        token=token,
        expire=expire,
        signature=signature,
        public_key=public_key,
        url_endpoint=url_endpoint,
        folder=folder,
    )
