"""Idempotent CLI script to create or verify an owner/admin account.

Reads credentials from CLI flags or environment variables:
  OWNER_NAME, OWNER_PHONE, OWNER_EMAIL, OWNER_PASSWORD
Never hardcodes credentials.
"""

from __future__ import annotations

import argparse
import os
import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import get_session_factory
from app.models.user import User

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
MIN_PHONE_LENGTH = 6


def _validate_owner_inputs(
    *,
    name: str,
    phone: str,
    password: str,
    email: str | None,
) -> tuple[str, str, str | None]:
    clean_name = name.strip()
    clean_phone = phone.strip()
    clean_email = email.strip().lower() if email and email.strip() else None

    if not clean_name:
        raise ValueError("Owner name must be non-empty.")
    if len(clean_phone) < MIN_PHONE_LENGTH or len(clean_phone) > 20:
        raise ValueError("Owner phone must be between 6 and 20 characters.")
    if not password or not password.strip():
        raise ValueError("Owner password must be non-empty.")
    if len(password) < MIN_PASSWORD_LENGTH or len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError(
            f"Owner password must be between {MIN_PASSWORD_LENGTH} and "
            f"{MAX_PASSWORD_LENGTH} characters."
        )
    if clean_email is not None and ("@" not in clean_email or len(clean_email) > 255):
        raise ValueError("Owner email must be a valid email address.")
    return clean_name, clean_phone, clean_email


def ensure_owner_user(
    session: Session,
    *,
    name: str,
    phone: str,
    password: str,
    email: str | None = None,
) -> tuple[User, bool]:
    """Create an admin/owner user if not present; return (user, created)."""
    clean_name, clean_phone, clean_email = _validate_owner_inputs(
        name=name,
        phone=phone,
        password=password,
        email=email,
    )

    existing = session.execute(select(User).where(User.phone == clean_phone)).scalar_one_or_none()
    if existing is not None:
        changed = False
        if existing.role != "admin":
            existing.role = "admin"
            changed = True
        if existing.status != "active":
            existing.status = "active"
            changed = True
        if clean_email is not None and existing.email is None:
            email_owner = session.execute(
                select(User.id).where(func.lower(User.email) == clean_email)
            ).scalar_one_or_none()
            if email_owner is not None and email_owner != existing.id:
                raise ValueError("Owner email is already assigned to a different account.")
            existing.email = clean_email
            changed = True
        if changed:
            session.flush()
        return existing, False

    if clean_email is not None:
        email_owner = session.execute(
            select(User.id).where(func.lower(User.email) == clean_email)
        ).scalar_one_or_none()
        if email_owner is not None:
            raise ValueError("Owner email is already assigned to a different account.")

    user = User(
        name=clean_name,
        phone=clean_phone,
        email=clean_email,
        password_hash=hash_password(password),
        role="admin",
        status="active",
    )
    session.add(user)
    session.flush()
    return user, True


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create or verify an Annapurna owner account.")
    parser.add_argument("--name", default=os.environ.get("OWNER_NAME", ""))
    parser.add_argument("--phone", default=os.environ.get("OWNER_PHONE", ""))
    parser.add_argument("--email", default=os.environ.get("OWNER_EMAIL", ""))
    parser.add_argument("--password", default=os.environ.get("OWNER_PASSWORD", ""))
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for idempotent owner creation."""
    args = _parse_args(argv)
    try:
        _validate_owner_inputs(
            name=args.name,
            phone=args.phone,
            password=args.password,
            email=args.email or None,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    with get_session_factory()() as session:
        try:
            user, created = ensure_owner_user(
                session,
                name=args.name,
                phone=args.phone,
                password=args.password,
                email=args.email or None,
            )
        except ValueError as exc:
            session.rollback()
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        session.commit()
        action = "Created" if created else "Verified existing"
        print(f"{action} owner/admin user id={user.id} phone={user.phone}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
