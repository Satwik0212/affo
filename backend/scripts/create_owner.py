"""Idempotent CLI script to create or verify an owner/admin account.

Reads credentials from CLI flags or environment variables:
  OWNER_NAME, OWNER_PHONE, OWNER_EMAIL, OWNER_PASSWORD
Never hardcodes credentials.
"""

from __future__ import annotations

import argparse
import os
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import get_session_factory
from app.models.user import User


def ensure_owner_user(
    session: Session,
    *,
    name: str,
    phone: str,
    password: str,
    email: str | None = None,
) -> tuple[User, bool]:
    """Create an admin/owner user if not present; return (user, created)."""
    if not name.strip() or not phone.strip() or not password:
        raise ValueError("name, phone, and password must all be non-empty.")

    existing = session.execute(select(User).where(User.phone == phone.strip())).scalar_one_or_none()
    if existing is not None:
        changed = False
        if existing.role != "admin":
            existing.role = "admin"
            changed = True
        if existing.status != "active":
            existing.status = "active"
            changed = True
        if changed:
            session.flush()
        return existing, False

    user = User(
        name=name.strip(),
        phone=phone.strip(),
        email=email.strip().lower() if email and email.strip() else None,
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
    if not args.name.strip() or not args.phone.strip() or not args.password:
        print(
            "Error: --name/--phone/--password (or OWNER_NAME, OWNER_PHONE, OWNER_PASSWORD) "
            "are required.",
            file=sys.stderr,
        )
        return 1

    with get_session_factory()() as session:
        user, created = ensure_owner_user(
            session,
            name=args.name,
            phone=args.phone,
            password=args.password,
            email=args.email or None,
        )
        session.commit()
        action = "Created" if created else "Verified existing"
        print(f"{action} owner/admin user id={user.id} phone={user.phone}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
