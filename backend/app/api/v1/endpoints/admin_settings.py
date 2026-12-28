"""Admin store settings endpoints for managing static UPI QR payment configuration."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.config import get_settings
from app.core.errors import ValidationDomainError
from app.db.session import get_db
from app.dependencies.security import require_csrf_origin
from app.models.store_setting import StoreSetting
from app.models.user import User
from app.schemas.settings import AdminUpiQrConfigResponse, AdminUpiQrUpdateRequest
from app.services import audit as audit_service

router = APIRouter(prefix="/admin/settings", tags=["admin-settings"])


def _to_admin_upi_qr_response(setting: StoreSetting | None) -> AdminUpiQrConfigResponse:
    qr_url = (
        setting.upi_qr_image_url.strip()
        if setting is not None and setting.upi_qr_image_url
        else None
    )
    return AdminUpiQrConfigResponse(
        upi_qr_enabled=bool(qr_url),
        upi_qr_image_url=qr_url,
        upi_id=setting.upi_id if setting is not None else None,
        upi_payee_name=setting.upi_payee_name if setting is not None else None,
        updated_at=setting.updated_at if setting is not None else None,
    )


@router.get("/upi-qr", response_model=AdminUpiQrConfigResponse)
def get_admin_upi_qr_settings(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminUpiQrConfigResponse:
    """Return the current admin UPI QR payment configuration."""
    setting = db.get(StoreSetting, 1)
    return _to_admin_upi_qr_response(setting)


@router.put(
    "/upi-qr",
    response_model=AdminUpiQrConfigResponse,
    dependencies=[Depends(require_csrf_origin)],
)
def update_admin_upi_qr_settings(
    payload: AdminUpiQrUpdateRequest,
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminUpiQrConfigResponse:
    """Configure or update the static UPI QR image and optional payee metadata."""
    settings = get_settings()
    endpoint = (settings.imagekit_url_endpoint or "").strip().rstrip("/")
    if endpoint and not payload.upi_qr_image_url.startswith(f"{endpoint}/"):
        raise ValidationDomainError(
            "upi_qr_image_url must belong to the configured ImageKit endpoint.",
            fields=[
                {
                    "field": "upi_qr_image_url",
                    "message": "URL must start with the configured ImageKit endpoint.",
                }
            ],
        )

    now = datetime.now(UTC)
    setting = db.scalar(
        select(StoreSetting).where(StoreSetting.id == 1).with_for_update()
    )
    if setting is None:
        setting = StoreSetting(
            id=1,
            upi_qr_image_url=payload.upi_qr_image_url,
            upi_id=payload.upi_id,
            upi_payee_name=payload.upi_payee_name,
            updated_by_user_id=admin_user.id,
            created_at=now,
            updated_at=now,
        )
        db.add(setting)
    else:
        setting.upi_qr_image_url = payload.upi_qr_image_url
        setting.upi_id = payload.upi_id
        setting.upi_payee_name = payload.upi_payee_name
        setting.updated_by_user_id = admin_user.id
        setting.updated_at = now

    db.flush()
    audit_service.record_audit_event_safe(
        db,
        actor_user_id=admin_user.id,
        action="settings.upi_qr.updated",
        entity_type="store_setting",
        entity_id="1",
        payload={
            "upi_qr_image_url": setting.upi_qr_image_url,
            "upi_id": setting.upi_id,
            "upi_payee_name": setting.upi_payee_name,
        },
    )
    db.commit()
    db.refresh(setting)
    return _to_admin_upi_qr_response(setting)


@router.delete(
    "/upi-qr",
    response_model=AdminUpiQrConfigResponse,
    dependencies=[Depends(require_csrf_origin)],
)
def delete_admin_upi_qr_settings(
    admin_user: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminUpiQrConfigResponse:
    """Disable static UPI QR payment by clearing the configured QR image URL."""
    now = datetime.now(UTC)
    setting = db.scalar(
        select(StoreSetting).where(StoreSetting.id == 1).with_for_update()
    )
    if setting is not None:
        setting.upi_qr_image_url = None
        setting.updated_by_user_id = admin_user.id
        setting.updated_at = now
        db.flush()

    audit_service.record_audit_event_safe(
        db,
        actor_user_id=admin_user.id,
        action="settings.upi_qr.deleted",
        entity_type="store_setting",
        entity_id="1",
        payload={"upi_qr_enabled": False},
    )
    db.commit()
    if setting is not None:
        db.refresh(setting)
    return _to_admin_upi_qr_response(setting)
