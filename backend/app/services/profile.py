"""Profile, account deletion, and saved address services."""

import re
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, ValidationDomainError
from app.models.address import Address
from app.models.deletion_request import DeletionRequest
from app.models.user import User
from app.repositories import addresses as addresses_repo
from app.schemas.address import AddressDto, CreateAddressPayload, UpdateAddressPayload
from app.schemas.auth import AuthCustomer
from app.schemas.profile import DeletionRequestResponse, UpdateProfileRequest
from app.services.auth import normalize_phone, to_auth_customer

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _to_address_dto(address: Address) -> AddressDto:
    return AddressDto(
        id=str(address.id),
        recipient_name=address.recipient_name,
        phone=address.phone,
        line1=address.line1,
        locality=address.locality,
        city=address.city,
        pincode=address.pincode,
        delivery_note=address.delivery_note,
        is_default=address.is_default,
    )


def get_profile(user: User) -> AuthCustomer:
    """Return the authenticated user's profile."""
    return to_auth_customer(user)


def _to_deletion_request_response(
    deletion_request: DeletionRequest,
) -> DeletionRequestResponse:
    return DeletionRequestResponse(
        request_id=str(deletion_request.id),
        status=deletion_request.status,
        submitted_at=deletion_request.submitted_at,
        resolved_at=deletion_request.resolved_at,
    )


def update_profile(
    session: Session,
    user: User,
    payload: UpdateProfileRequest,
) -> AuthCustomer:
    """Update the authenticated user's name, email, or phone."""
    conflict_filters = []
    fields_set = payload.model_fields_set

    if "name" in fields_set:
        if payload.name is None or not payload.name.strip():
            raise ValidationDomainError(
                "Name cannot be blank.",
                fields=[{"field": "name", "message": "Name cannot be blank."}],
            )
        user.name = payload.name.strip()

    if "phone" in fields_set:
        if payload.phone is None or not payload.phone.strip():
            raise ValidationDomainError(
                "Phone cannot be blank.",
                fields=[{"field": "phone", "message": "Phone cannot be blank."}],
            )
        normalized_phone = normalize_phone(payload.phone)
        if normalized_phone != user.phone:
            conflict_filters.append(User.phone == normalized_phone)
            user.phone = normalized_phone
            user.phone_verified_at = None

    if "email" in fields_set:
        if payload.email is None:
            if user.email is not None:
                user.email = None
                user.email_verified_at = None
        else:
            cleaned_email = payload.email.strip().lower()
            if not cleaned_email or not _EMAIL_RE.match(cleaned_email):
                raise ValidationDomainError(
                    "Invalid email address.",
                    fields=[{"field": "email", "message": "Invalid email address."}],
                )
            if cleaned_email != (user.email or "").lower():
                conflict_filters.append(func.lower(User.email) == cleaned_email)
                user.email = cleaned_email
                user.email_verified_at = None

    if conflict_filters:
        existing_stmt = select(User.id).where(User.id != user.id, or_(*conflict_filters))
        if session.scalar(existing_stmt) is not None:
            raise ConflictError("Phone or email is already in use by another account.")

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError("Phone or email is already in use by another account.") from exc

    session.refresh(user)
    return to_auth_customer(user)


def request_account_deletion(
    session: Session,
    user: User,
) -> DeletionRequestResponse:
    """Create or return an active pending account deletion request."""
    session.scalar(select(User.id).where(User.id == user.id).with_for_update())

    existing_stmt = select(DeletionRequest).where(
        DeletionRequest.user_id == user.id,
        DeletionRequest.status == "pending",
    )
    existing = session.scalar(existing_stmt)
    if existing is not None:
        return _to_deletion_request_response(existing)

    deletion_request = DeletionRequest(user_id=user.id, status="pending")
    session.add(deletion_request)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        existing = session.scalar(existing_stmt)
        if existing is not None:
            return _to_deletion_request_response(existing)
        raise

    session.refresh(deletion_request)
    return _to_deletion_request_response(deletion_request)


def list_account_deletion_requests(
    session: Session,
    user: User,
) -> list[DeletionRequestResponse]:
    """List account deletion requests owned by the authenticated user."""
    rows = list(
        session.scalars(
            select(DeletionRequest)
            .where(DeletionRequest.user_id == user.id)
            .order_by(DeletionRequest.submitted_at.desc(), DeletionRequest.id.desc())
        )
    )
    return [_to_deletion_request_response(row) for row in rows]


def get_account_deletion_request(
    session: Session,
    user: User,
    request_id: str,
) -> DeletionRequestResponse:
    """Return a single account deletion request owned by the authenticated user."""
    try:
        parsed_id = uuid.UUID(request_id)
    except ValueError as exc:
        raise NotFoundError(f"Deletion request {request_id} not found") from exc

    row = session.scalar(
        select(DeletionRequest).where(
            DeletionRequest.id == parsed_id,
            DeletionRequest.user_id == user.id,
        )
    )
    if row is None:
        raise NotFoundError(f"Deletion request {request_id} not found")
    return _to_deletion_request_response(row)


def list_addresses(session: Session, user: User) -> list[AddressDto]:
    """List saved addresses belonging to the current user."""
    rows = addresses_repo.list_user_addresses(session, user.id)
    return [_to_address_dto(row) for row in rows]


def create_address(
    session: Session,
    user: User,
    payload: CreateAddressPayload,
) -> AddressDto:
    """Create a saved delivery address for the current user."""
    addresses_repo.lock_user_for_addresses(session, user.id)
    if payload.is_default:
        addresses_repo.clear_default_addresses(session, user.id)

    address = Address(
        user_id=user.id,
        recipient_name=payload.recipient_name.strip(),
        phone=payload.phone.strip(),
        line1=payload.line1.strip(),
        locality=payload.locality.strip(),
        city=payload.city.strip(),
        pincode=payload.pincode.strip(),
        delivery_note=payload.delivery_note.strip() if payload.delivery_note else None,
        is_default=payload.is_default,
    )
    created = addresses_repo.add_address(session, address)
    session.commit()
    return _to_address_dto(created)


def _parse_address_id(address_id: str) -> uuid.UUID:
    try:
        return uuid.UUID(address_id)
    except ValueError as exc:
        raise NotFoundError(f"Address {address_id} not found") from exc


def update_address(
    session: Session,
    user: User,
    address_id: str,
    payload: UpdateAddressPayload,
) -> AddressDto:
    """Update an address owned by the current user."""
    parsed_id = _parse_address_id(address_id)
    addresses_repo.lock_user_for_addresses(session, user.id)
    address = addresses_repo.get_user_address(session, user.id, parsed_id)
    if address is None:
        raise NotFoundError(f"Address {address_id} not found")

    if payload.is_default is True:
        addresses_repo.clear_default_addresses(session, user.id, exclude_id=address.id)

    if payload.recipient_name is not None:
        address.recipient_name = payload.recipient_name.strip()
    if payload.phone is not None:
        address.phone = payload.phone.strip()
    if payload.line1 is not None:
        address.line1 = payload.line1.strip()
    if payload.locality is not None:
        address.locality = payload.locality.strip()
    if payload.city is not None:
        address.city = payload.city.strip()
    if payload.pincode is not None:
        address.pincode = payload.pincode.strip()
    if payload.delivery_note is not None:
        address.delivery_note = payload.delivery_note.strip() or None
    if payload.is_default is not None:
        address.is_default = payload.is_default

    session.commit()
    session.refresh(address)
    return _to_address_dto(address)


def delete_address(
    session: Session,
    user: User,
    address_id: str,
) -> None:
    """Delete an address owned by the current user."""
    parsed_id = _parse_address_id(address_id)
    addresses_repo.lock_user_for_addresses(session, user.id)
    address = addresses_repo.get_user_address(session, user.id, parsed_id)
    if address is None:
        raise NotFoundError(f"Address {address_id} not found")

    was_default = address.is_default
    addresses_repo.delete_address(session, address)
    if was_default:
        fallback = addresses_repo.get_next_fallback_default_address(session, user.id)
        if fallback is not None:
            fallback.is_default = True
            session.flush()
    session.commit()
